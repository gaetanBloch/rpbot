"""In-memory session manager for conversation history tracking.

Sessions live on the local heap as Python dicts. Each session holds the
conversation history for a (character, user) pair. The session key defaults
to a deterministic composite of ``(char_uuid, user_name)`` but can be
overridden with an explicit ``session_id``.

Sessions have configurable TTL (default: infinite, i.e. ``RPBOT_SESSION_TTL=0``).
A background cleanup task removes expired sessions when TTL > 0.
"""

import asyncio
import contextlib
import logging
import time
import uuid
from typing import Any

from pydantic import BaseModel, Field

from rpbot.config import Settings
from rpbot.models import ChatMessage, MessageContent, content_as_text

logger = logging.getLogger("rpbot.sessions")
user_logger = logging.getLogger("rpbot.user")

# Namespace UUID for deterministic session UUID generation.
_SESSION_UUID_NAMESPACE = uuid.UUID("c5d3e4f6-a7b8-4c90-d1e2-3f4a5b6c7d8e")


def _generate_session_id(character_uuid: str, user_name: str) -> str:
    """Generate a deterministic session ID from character UUID + user name."""
    return str(uuid.uuid5(_SESSION_UUID_NAMESPACE, f"{character_uuid}:{user_name}"))


def estimate_tokens(content: MessageContent) -> int:
    """Estimate token count using a simple heuristic.

    Uses ~4 chars per token as a rough approximation for English text.
    This is close enough for local LLMs (actual tokenizer varies by model).
    Accepts both plain strings and multimodal content arrays.
    """
    text = content_as_text(content) if not isinstance(content, str) else content
    return max(1, len(text) // 4) if text else 0


class ExchangeTokenCounts(BaseModel):
    """Token count breakdown for an exchange."""

    context_total: int = 0
    per_message: list[int] = Field(default_factory=list)
    user_message: int = 0
    assistant_response: int = 0
    grand_total: int = 0


class ExchangeTiming(BaseModel):
    """Timing information for an exchange."""

    started_at: float = 0.0
    completed_at: float = 0.0
    duration_ms: float = 0.0


class LoreEntryInfo(BaseModel):
    """Debug info for a single lore entry."""

    content_preview: str = ""
    keys: list[str] = Field(default_factory=list)
    secondary_keys: list[str] = Field(default_factory=list)
    constant: bool = False
    activated: bool = False
    position: str = "before_char"


class ExchangeLoreInfo(BaseModel):
    """Lore injection debug info for an exchange."""

    requested_ids: list[str] = Field(default_factory=list)
    available_entries: int = 0
    activated_entries: int = 0
    entries: list[LoreEntryInfo] = Field(default_factory=list)


class ExchangeRecord(BaseModel):
    """Full record of a single user→assistant exchange.

    Captures the complete assembled prompt (including system messages,
    character card, lore injections), all LLM parameters, the raw
    user/assistant messages, token counts, and timing data.
    """

    context_messages: list[ChatMessage] = Field(default_factory=list)
    llm_params: dict[str, Any] = Field(default_factory=dict)
    user_message: str = ""
    assistant_response: str = ""
    token_counts: ExchangeTokenCounts = Field(default_factory=ExchangeTokenCounts)
    timing: ExchangeTiming = Field(default_factory=ExchangeTiming)
    lore_info: ExchangeLoreInfo = Field(default_factory=ExchangeLoreInfo)
    system_prompt: str = ""
    timestamp: float = Field(default_factory=time.time)


class Session(BaseModel):
    """In-memory session holding conversation history for a character+user pair."""

    id: str
    character_id: str
    character_uuid: str
    user_name: str
    messages: list[ChatMessage] = Field(default_factory=list)
    exchanges: list[ExchangeRecord] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.time)
    last_active: float = Field(default_factory=time.time)
    metadata: dict = Field(default_factory=dict)


class SessionSummary(BaseModel):
    """Lightweight session info for list responses."""

    id: str
    character_id: str
    character_uuid: str
    user_name: str
    message_count: int
    created_at: float
    last_active: float


class SessionManager:
    """In-memory session store with optional TTL-based expiry.

    Args:
        settings: Application settings (reads ``session_ttl`` and
            ``session_cleanup_interval``).
    """

    def __init__(self, settings: Settings) -> None:
        self._sessions: dict[str, Session] = {}
        self._ttl = settings.session_ttl
        self._cleanup_interval = settings.session_cleanup_interval
        self._cleanup_task: asyncio.Task | None = None

    def get_or_create(
        self,
        character_uuid: str,
        character_id: str,
        user_name: str,
        session_id: str | None = None,
    ) -> Session:
        """Get an existing session or create a new one.

        If ``session_id`` is provided, it is used directly. Otherwise, a
        deterministic ID is generated from ``character_uuid`` + ``user_name``.

        Args:
            character_uuid: The character's deterministic UUID.
            character_id: The character's filename stem.
            user_name: The user's display name.
            session_id: Optional explicit session ID override.

        Returns:
            The existing or newly created :class:`Session`.
        """
        if session_id is None:
            session_id = _generate_session_id(character_uuid, user_name)

        if session_id in self._sessions:
            session = self._sessions[session_id]
            session.last_active = time.time()
            return session

        session = Session(
            id=session_id,
            character_id=character_id,
            character_uuid=character_uuid,
            user_name=user_name,
        )
        self._sessions[session_id] = session
        logger.info(
            "Created session %s for character=%s user=%s",
            session_id,
            character_id,
            user_name,
        )
        return session

    def create_with_messages(
        self,
        character_uuid: str,
        character_id: str,
        user_name: str,
        messages: list[ChatMessage],
        session_id: str | None = None,
    ) -> Session:
        """Create a session pre-populated with messages.

        Used for importing conversation history so the server has context
        for subsequent chat requests. If a session with the same ID already
        exists, it is replaced.

        Args:
            character_uuid: The character's deterministic UUID.
            character_id: The character's filename stem.
            user_name: The user's display name.
            messages: Pre-existing conversation messages.
            session_id: Optional explicit session ID override.

        Returns:
            The newly created :class:`Session`.
        """
        if session_id is None:
            session_id = _generate_session_id(character_uuid, user_name)

        session = Session(
            id=session_id,
            character_id=character_id,
            character_uuid=character_uuid,
            user_name=user_name,
            messages=messages,
        )
        self._sessions[session_id] = session
        logger.info(
            "Created session %s with %d messages for character=%s user=%s",
            session_id,
            len(messages),
            character_id,
            user_name,
        )
        return session

    def get(self, session_id: str) -> Session | None:
        """Get a session by ID, or None if not found."""
        session = self._sessions.get(session_id)
        if session is not None:
            session.last_active = time.time()
        return session

    def reset(self, session_id: str) -> Session | None:
        """Reset a session: clear messages, update timestamps.

        The session object is preserved (metadata kept), but messages are
        cleared and timestamps reset.

        Returns:
            The reset session, or None if not found.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None

        cleared_count = len(session.messages)
        session.messages = []
        session.exchanges = []
        session.created_at = time.time()
        session.last_active = time.time()
        logger.info("Reset session %s", session_id)
        user_logger.info(
            "Session reset: id=%s, character=%s, user=%s, cleared=%d messages",
            session_id[:8],
            session.character_id,
            session.user_name,
            cleared_count,
        )
        return session

    def update_user_name(self, session_id: str, user_name: str) -> Session | None:
        """Update the user name on an existing session.

        Returns:
            The updated session, or None if not found.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None
        old_name = session.user_name
        session.user_name = user_name
        session.last_active = time.time()
        logger.info(
            "Session %s user_name updated: %r → %r",
            session_id[:8],
            old_name,
            user_name,
        )
        return session

    def edit_message(
        self, session_id: str, message_index: int, content: MessageContent
    ) -> Session | None:
        """Edit the content of a specific message in a session.

        Returns:
            The updated session, or None if not found or index out of range.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if message_index < 0 or message_index >= len(session.messages):
            return None
        old_content = content_as_text(session.messages[message_index].content)[:80]
        session.messages[message_index] = ChatMessage(
            role=session.messages[message_index].role,
            content=content,
        )
        session.last_active = time.time()
        logger.info(
            "Session %s message[%d] edited: %r → %r",
            session_id[:8],
            message_index,
            old_content,
            content_as_text(content)[:80],
        )
        return session

    def delete_message(self, session_id: str, message_index: int) -> Session | None:
        """Delete a message at a specific index from a session.

        If the deleted message is an assistant message, the corresponding
        exchange record is also removed.

        Returns:
            The updated session, or None if not found or index out of range.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if message_index < 0 or message_index >= len(session.messages):
            return None

        msg = session.messages[message_index]

        # If assistant message, find and remove the matching exchange
        if msg.role == "assistant":
            # Count which assistant message this is (0-based)
            assistant_idx = sum(
                1 for m in session.messages[:message_index] if m.role == "assistant"
            )
            if assistant_idx < len(session.exchanges):
                session.exchanges.pop(assistant_idx)

        session.messages.pop(message_index)
        session.last_active = time.time()
        logger.info(
            "Session %s message[%d] deleted: role=%s, content=%r",
            session_id[:8],
            message_index,
            msg.role,
            content_as_text(msg.content)[:80],
        )
        return session

    def truncate_messages(self, session_id: str, count: int) -> Session | None:
        """Truncate session messages to keep only the first ``count`` messages.

        Returns:
            The updated session, or None if not found.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if count < 0 or count >= len(session.messages):
            return session
        removed = len(session.messages) - count
        session.messages = session.messages[:count]
        session.last_active = time.time()
        logger.info(
            "Session %s truncated to %d messages (removed %d)",
            session_id[:8],
            count,
            removed,
        )
        return session

    def delete(self, session_id: str) -> bool:
        """Delete a session entirely.

        Returns:
            True if the session existed and was deleted.
        """
        if session_id in self._sessions:
            session = self._sessions[session_id]
            user_logger.info(
                "Session deleted: id=%s, character=%s, user=%s, messages=%d",
                session_id[:8],
                session.character_id,
                session.user_name,
                len(session.messages),
            )
            del self._sessions[session_id]
            logger.info("Deleted session %s", session_id)
            return True
        return False

    def list_sessions(self, character_uuid: str | None = None) -> list[SessionSummary]:
        """List all sessions, optionally filtered by character UUID.

        Returns:
            A list of :class:`SessionSummary` sorted by last_active (most recent first).
        """
        sessions = self._sessions.values()
        if character_uuid is not None:
            sessions = [s for s in sessions if s.character_uuid == character_uuid]

        summaries = [
            SessionSummary(
                id=s.id,
                character_id=s.character_id,
                character_uuid=s.character_uuid,
                user_name=s.user_name,
                message_count=len(s.messages),
                created_at=s.created_at,
                last_active=s.last_active,
            )
            for s in sessions
        ]
        return sorted(summaries, key=lambda s: s.last_active, reverse=True)

    def append_exchange(
        self,
        session_id: str,
        user_messages: list[ChatMessage],
        assistant_message: ChatMessage,
        *,
        context_messages: list[ChatMessage] | None = None,
        llm_params: dict[str, Any] | None = None,
        started_at: float = 0.0,
        completed_at: float = 0.0,
        lore_info: ExchangeLoreInfo | None = None,
        system_prompt: str = "",
    ) -> None:
        """Append a user+assistant exchange to a session's history.

        Args:
            session_id: The session to update.
            user_messages: The user's original messages from this turn.
            assistant_message: The assistant's reply.
            context_messages: The full assembled prompt sent to the LLM.
            llm_params: All LLM request parameters.
            started_at: Unix timestamp when the LLM request started.
            completed_at: Unix timestamp when the LLM response completed.
            lore_info: Lore injection debug info (requested, available, activated).
            system_prompt: Extra system prompt text injected for this exchange.
        """
        session = self._sessions.get(session_id)
        if session is None:
            return

        for msg in user_messages:
            if msg.role in ("user", "assistant"):
                session.messages.append(msg)
        session.messages.append(assistant_message)
        session.last_active = time.time()

        last_user = next(
            (content_as_text(m.content)[:100] for m in reversed(user_messages) if m.role == "user"),
            "",
        )

        # Compute token counts
        ctx = context_messages or []
        per_message = [estimate_tokens(m.content) for m in ctx]
        context_total = sum(per_message)
        user_tokens = estimate_tokens(last_user)
        assistant_tokens = estimate_tokens(content_as_text(assistant_message.content))

        token_counts = ExchangeTokenCounts(
            context_total=context_total,
            per_message=per_message,
            user_message=user_tokens,
            assistant_response=assistant_tokens,
            grand_total=context_total + assistant_tokens,
        )

        duration_ms = (completed_at - started_at) * 1000 if started_at and completed_at else 0.0
        timing = ExchangeTiming(
            started_at=started_at,
            completed_at=completed_at,
            duration_ms=round(duration_ms, 1),
        )

        # Store full exchange record for inspect
        session.exchanges.append(
            ExchangeRecord(
                context_messages=ctx,
                llm_params=llm_params or {},
                user_message=last_user,
                assistant_response=content_as_text(assistant_message.content),
                token_counts=token_counts,
                timing=timing,
                lore_info=lore_info or ExchangeLoreInfo(),
                system_prompt=system_prompt,
            )
        )

        user_logger.info(
            "Session exchange: id=%s, user=%r → assistant=%r (%d chars), total=%d msgs",
            session_id[:8],
            last_user,
            content_as_text(assistant_message.content)[:100],
            len(content_as_text(assistant_message.content)),
            len(session.messages),
        )

    def _cleanup_expired(self) -> int:
        """Remove sessions that have exceeded the TTL.

        Returns:
            The number of sessions removed.
        """
        if self._ttl <= 0:
            return 0

        cutoff = time.time() - self._ttl
        expired = [sid for sid, s in self._sessions.items() if s.last_active < cutoff]
        for sid in expired:
            del self._sessions[sid]

        if expired:
            logger.info("Cleaned up %d expired session(s)", len(expired))
        return len(expired)

    async def start_cleanup_loop(self) -> None:
        """Start the background cleanup loop (call during lifespan startup)."""
        if self._ttl <= 0:
            logger.debug("Session TTL is 0, cleanup loop disabled")
            return

        async def _loop() -> None:
            while True:
                await asyncio.sleep(self._cleanup_interval)
                self._cleanup_expired()

        self._cleanup_task = asyncio.create_task(_loop())
        logger.info(
            "Session cleanup loop started (TTL=%ds, interval=%ds)",
            self._ttl,
            self._cleanup_interval,
        )

    async def stop_cleanup_loop(self) -> None:
        """Stop the background cleanup loop (call during lifespan shutdown)."""
        if self._cleanup_task is not None:
            self._cleanup_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._cleanup_task
            self._cleanup_task = None
            logger.debug("Session cleanup loop stopped")

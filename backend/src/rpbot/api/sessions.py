"""Session management endpoints.

Provides listing, retrieval, update, and deletion of in-memory conversation
sessions.  Sessions are auto-created when chatting with a character and track
conversation history across requests.

Endpoints:

- ``GET /v1/sessions`` — list all sessions (optional ``?character_uuid=`` filter)
- ``GET /v1/sessions/{session_id}`` — get session detail (messages, metadata)
- ``PATCH /v1/sessions/{session_id}`` — update session fields (e.g. user_name)
- ``DELETE /v1/sessions/{session_id}`` — delete a session
"""

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from rpbot.models import ChatMessage, content_as_text
from rpbot.sessions import Session, SessionManager, SessionSummary

logger = logging.getLogger("rpbot.api.sessions")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(prefix="/v1/sessions", tags=["sessions"])


def _get_session_manager(request: Request) -> SessionManager:
    """Retrieve the SessionManager from app state."""
    manager = getattr(request.app.state, "session_manager", None)
    if manager is None:
        raise HTTPException(status_code=500, detail="Session manager not available.")
    return manager


@router.get("", response_model=list[SessionSummary])
async def list_sessions(
    request: Request,
    character_uuid: str | None = None,
) -> list[SessionSummary]:
    """List all active sessions.

    Optionally filter by character UUID using the ``character_uuid``
    query parameter.
    """
    logger.debug("GET /v1/sessions requested (character_uuid=%s)", character_uuid)
    manager = _get_session_manager(request)
    sessions = manager.list_sessions(character_uuid=character_uuid)
    user_logger.info(
        "Sessions listed: %d [%s]",
        len(sessions),
        ", ".join(f"{s.character_id}/{s.user_name} ({s.message_count} msgs)" for s in sessions),
    )
    return sessions


class CreateSessionRequest(BaseModel):
    """Request body for creating a session with pre-populated messages."""

    character_uuid: str
    character_id: str
    user_name: str
    messages: list[ChatMessage] = []
    session_id: str | None = None


@router.post("", response_model=Session, status_code=201)
async def create_session(request: Request, body: CreateSessionRequest) -> Session:
    """Create a new session, optionally pre-populated with messages.

    Used by the frontend to sync imported conversation history to the server
    so that subsequent chat requests have full context.
    """
    logger.info(
        "POST /v1/sessions — character=%s, user=%s, messages=%d",
        body.character_id,
        body.user_name,
        len(body.messages),
    )
    manager = _get_session_manager(request)

    session = manager.create_with_messages(
        character_uuid=body.character_uuid,
        character_id=body.character_id,
        user_name=body.user_name,
        messages=body.messages,
        session_id=body.session_id,
    )
    user_logger.info(
        "Session created via API: id=%s, character=%s, user=%s, messages=%d",
        session.id[:8],
        session.character_id,
        session.user_name,
        len(session.messages),
    )
    return session


@router.get("/{session_id}", response_model=Session)
async def get_session(session_id: str, request: Request) -> Session:
    """Get full session details including message history."""
    logger.debug("GET /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )
    last_msg = (
        content_as_text(session.messages[-1].content)[:100] if session.messages else "(empty)"
    )
    user_logger.info(
        "Session detail: id=%s, character=%s, user=%s, messages=%d, last=%s",
        session.id[:8],
        session.character_id,
        session.user_name,
        len(session.messages),
        last_msg,
    )
    return session


class SessionUpdate(BaseModel):
    """Request body for updating session fields."""

    user_name: str | None = None


class MessageEdit(BaseModel):
    """Request body for editing a single message in a session."""

    message_index: int
    content: str


@router.patch("/{session_id}", response_model=SessionSummary)
async def update_session(session_id: str, body: SessionUpdate, request: Request) -> SessionSummary:
    """Update mutable session fields (currently: user_name)."""
    logger.info("PATCH /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    if body.user_name is not None:
        manager.update_user_name(session_id, body.user_name)

    return SessionSummary(
        id=session.id,
        character_id=session.character_id,
        character_uuid=session.character_uuid,
        user_name=session.user_name,
        message_count=len(session.messages),
        created_at=session.created_at,
        last_active=session.last_active,
    )


@router.put("/{session_id}/messages", response_model=dict[str, str])
async def edit_session_message(
    session_id: str, body: MessageEdit, request: Request
) -> dict[str, str]:
    """Edit a specific message in a session's conversation history.

    Replaces the content of the message at ``message_index`` in the session's
    message list. Useful for correcting mistakes or branching conversations
    without starting over.
    """
    logger.info("PUT /v1/sessions/%s/messages — index=%d", session_id, body.message_index)
    manager = _get_session_manager(request)

    result = manager.edit_message(session_id, body.message_index, body.content)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found or message index out of range.",
        )
    user_logger.info(
        "Message edited: session=%s, index=%d, new_length=%d",
        session_id[:8],
        body.message_index,
        len(body.content),
    )
    return {"status": "updated", "message_index": str(body.message_index)}


@router.delete("/{session_id}/messages/{message_index}", response_model=dict[str, str])
async def delete_session_message(
    session_id: str, message_index: int, request: Request
) -> dict[str, str]:
    """Delete a specific message from a session's conversation history.

    Removes the message at ``message_index``. If the message is an assistant
    message, its corresponding exchange record is also removed.
    """
    logger.info("DELETE /v1/sessions/%s/messages/%d", session_id, message_index)
    manager = _get_session_manager(request)

    result = manager.delete_message(session_id, message_index)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found or message index out of range.",
        )
    user_logger.info(
        "Message deleted: session=%s, index=%d, remaining=%d",
        session_id[:8],
        message_index,
        len(result.messages),
    )
    return {"status": "deleted", "message_index": str(message_index)}


class MessageTruncate(BaseModel):
    """Request body for truncating session messages."""

    count: int


@router.put("/{session_id}/truncate", response_model=dict[str, str])
async def truncate_session_messages(
    session_id: str, body: MessageTruncate, request: Request
) -> dict[str, str]:
    """Truncate session messages to keep only the first ``count`` messages.

    Used by the swipe/regenerate feature to remove duplicate messages that
    accumulate when re-sending the same user message for alternative responses.
    """
    logger.info("PUT /v1/sessions/%s/truncate — count=%d", session_id, body.count)
    manager = _get_session_manager(request)

    result = manager.truncate_messages(session_id, body.count)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )
    user_logger.info(
        "Session truncated: id=%s, now=%d messages",
        session_id[:8],
        len(result.messages),
    )
    return {"status": "truncated", "message_count": str(len(result.messages))}


@router.delete("/{session_id}")
async def delete_session(session_id: str, request: Request) -> dict[str, str]:
    """Delete a session and its conversation history."""
    logger.info("DELETE /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    # Capture info before deletion for logging
    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )
    char_id = session.character_id
    user_name = session.user_name
    msg_count = len(session.messages)

    manager.delete(session_id)
    user_logger.info(
        "Session deleted: id=%s, character=%s, user=%s, messages=%d",
        session_id[:8],
        char_id,
        user_name,
        msg_count,
    )
    return {"status": "deleted", "id": session_id}

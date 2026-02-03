"""UUID-based character chat endpoint.

Provides ``POST /v1/characters/{char_id}/chat/completions`` for chat
completions scoped to a specific character, identified by its deterministic
UUID.  The character UUID is resolved server-side to a character card, which
is fed into the prompt pipeline before the request reaches the LLM.

Body-level ``character_id`` and ``character_card`` fields are ignored — the
path UUID is authoritative.
"""

import json as _json
import logging
import time

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from rpbot.models import ChatCompletionResponse, ChatMessage, ChatRequest, RpbotExtensions
from rpbot.prompt import build_prompt
from rpbot.prompt.models import WorldInfoEntry
from rpbot.sessions import ExchangeLoreInfo, LoreEntryInfo, _generate_session_id

logger = logging.getLogger("rpbot.api.character_chat")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(prefix="/v1/characters", tags=["character-chat"])


def _collect_extra_lore(
    request: Request,
    chat_request: ChatRequest,
    character_card=None,
) -> list[WorldInfoEntry]:
    """Collect world info entries from all lore scopes.

    Scopes (in order, deduplicated):
    1. Global lore (``RPBOT_GLOBAL_LORE`` setting)
    2. Character-bound lore (``data.extensions.world`` + ``extra_lore``)
    3. Per-request lore (``lore_ids`` field on the chat request body)
    """
    lore_store = getattr(request.app.state, "lore_store", None)
    if lore_store is None:
        return []

    settings = getattr(request.app.state, "_settings", None)
    seen: set[str] = set()
    ordered_ids: list[str] = []

    def _add(lore_id: str) -> None:
        if lore_id and lore_id not in seen:
            seen.add(lore_id)
            ordered_ids.append(lore_id)

    # 1. Global lore
    if settings and settings.global_lore:
        for lid in settings.global_lore.split(","):
            _add(lid.strip())

    # 2. Character-bound lore
    if character_card is not None:
        card_v2 = character_card.as_v2()
        extensions = card_v2.extensions or {}
        world = extensions.get("world")
        if isinstance(world, str) and world:
            _add(world)
        extra_lore = extensions.get("extra_lore")
        if isinstance(extra_lore, list):
            for lid in extra_lore:
                if isinstance(lid, str):
                    _add(lid)

    # 3. Per-request lore
    if chat_request.lore_ids:
        for lid in chat_request.lore_ids:
            _add(lid)

    # Load entries
    entries: list[WorldInfoEntry] = []
    for lore_id in ordered_ids:
        try:
            entries.extend(lore_store.get_world_info_entries(lore_id))
        except KeyError:
            logger.warning("Lorebook '%s' not found, skipping", lore_id)

    return entries


@router.post("/{char_id}/chat/completions", response_model=ChatCompletionResponse)
async def character_chat_completions(
    char_id: str,
    chat_request: ChatRequest,
    request: Request,
):
    """Send messages to the LLM with a character identified by UUID.

    The ``char_id`` path parameter is a deterministic UUID that maps to a
    server-side character card.  The prompt pipeline injects the character
    context before forwarding to the LLM.

    Supports both streaming (``stream: true``) and non-streaming responses.
    Session handling is integrated when a SessionManager is available on
    app state.
    """
    character_store = getattr(request.app.state, "character_store", None)
    if character_store is None:
        raise HTTPException(status_code=500, detail="Character store not available.")

    # Resolve UUID → character_id → card
    try:
        character_id = character_store.resolve_uuid(char_id)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Character with UUID '{char_id}' not found.",
        ) from None

    try:
        card = character_store.get_card(character_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Failed to parse character '{character_id}': {exc}",
        ) from None

    # Collect standalone lore entries (all 3 scopes)
    extra_entries = _collect_extra_lore(request, chat_request, character_card=card)

    # Build lore debug info before scanning (captures all entries + keywords)
    lore_entry_infos = [
        LoreEntryInfo(
            content_preview=e.content[:120] if e.content else "",
            keys=list(e.keys) if e.keys else [],
            secondary_keys=list(e.secondary_keys) if e.secondary_keys else [],
            constant=e.constant,
            position=e.position,
            activated=False,  # updated after scan
        )
        for e in extra_entries
    ]

    # Force-inject: mark all entries as constant so WorldInfoScanner always includes them
    if chat_request.force_lore and extra_entries:
        extra_entries = [
            WorldInfoEntry(
                keys=e.keys,
                secondary_keys=e.secondary_keys,
                content=e.content,
                enabled=e.enabled,
                insertion_order=e.insertion_order,
                case_sensitive=e.case_sensitive,
                selective=e.selective,
                constant=True,
                position=e.position,
                priority=e.priority,
            )
            for e in extra_entries
        ]
        user_logger.info("Force-lore enabled: all %d entries marked constant", len(extra_entries))

    if extra_entries:
        user_logger.info(
            "Lore available: %d entries from %s",
            len(extra_entries),
            ", ".join(dict.fromkeys(lid for lid in (chat_request.lore_ids or [])))
            or "character-bound/global",
        )

    # Session handling
    session = None
    session_manager = getattr(request.app.state, "session_manager", None)
    original_user_messages = list(chat_request.messages)

    if session_manager is not None:
        char_uuid = character_store.get_uuid(character_id)

        if chat_request.reset_session and chat_request.session_id:
            session_manager.reset(chat_request.session_id)
            user_logger.info(
                "Session reset: id=%s, character=%s",
                chat_request.session_id[:8],
                character_id,
            )

        existing = (
            session_manager.get(
                chat_request.session_id or _generate_session_id(char_uuid, chat_request.user_name)
            )
            if not chat_request.reset_session
            else None
        )

        session = session_manager.get_or_create(
            session_id=chat_request.session_id,
            character_uuid=char_uuid,
            character_id=character_id,
            user_name=chat_request.user_name,
        )

        if existing is None:
            user_logger.info(
                "Session created: id=%s, character=%s (%s), user=%s",
                session.id[:8],
                character_id,
                card.data.name,
                chat_request.user_name,
            )
        else:
            user_logger.info(
                "Session resumed: id=%s, character=%s, user=%s",
                session.id[:8],
                character_id,
                chat_request.user_name,
            )

        # Prepend session history to request messages
        if session.messages:
            user_logger.info(
                "Session history prepended: %d messages for session %s",
                len(session.messages),
                session.id[:8],
            )
            combined = list(session.messages) + list(chat_request.messages)
            chat_request = chat_request.model_copy(update={"messages": combined})

    # Inject extra system prompt if provided
    extra_sys = chat_request.extra_system_prompt or ""
    if extra_sys:
        prepend_msg = ChatMessage(role="system", content=extra_sys)
        chat_request = chat_request.model_copy(
            update={"messages": [prepend_msg, *list(chat_request.messages)]}
        )

    # Apply prompt pipeline (ignoring body-level character_id/character_card)
    chat_request = build_prompt(
        chat_request,
        card,
        user_name=chat_request.user_name,
        extra_entries=extra_entries if extra_entries else None,
    )

    # Determine which lore entries were activated (appear in assembled messages)
    assembled_context = list(chat_request.messages)
    assembled_text = " ".join(m.content for m in assembled_context if m.role == "system")
    activated_count = 0
    for info in lore_entry_infos:
        if info.content_preview and info.content_preview[:80] in assembled_text:
            info.activated = True
            activated_count += 1

    lore_info = ExchangeLoreInfo(
        requested_ids=list(chat_request.lore_ids or []),
        available_entries=len(lore_entry_infos),
        activated_entries=activated_count,
        entries=lore_entry_infos,
    )
    llm_params = {
        "model": chat_request.model,
        "temperature": chat_request.temperature,
        "max_tokens": chat_request.max_tokens,
        "top_p": chat_request.top_p,
        "top_k": chat_request.top_k,
        "min_p": chat_request.min_p,
        "repeat_penalty": chat_request.repeat_penalty,
        "frequency_penalty": chat_request.frequency_penalty,
        "presence_penalty": chat_request.presence_penalty,
        "seed": chat_request.seed,
        "logit_bias": chat_request.logit_bias,
        "stop": chat_request.stop,
        "n": chat_request.n,
        "stream": chat_request.stream,
    }

    logger.info(
        "POST /v1/characters/%s/chat/completions — character=%s, model=%s, messages=%d, stream=%s",
        char_id,
        character_id,
        chat_request.model,
        len(chat_request.messages),
        chat_request.stream,
    )
    user_logger.info(
        "Character chat: uuid=%s, character=%s, character_name=%s, "
        "user_name=%s, messages=%d, last_user_msg=%s",
        char_id,
        character_id,
        card.data.name,
        chat_request.user_name,
        len(chat_request.messages),
        next(
            (m.content[:200] for m in reversed(chat_request.messages) if m.role == "user"),
            None,
        ),
    )

    llm_client = request.app.state.llm_client
    if chat_request.stream:

        async def _stream_with_session():
            """Wrap the LLM stream to capture content and persist to session."""
            # Emit session_id as the first SSE event so the client can track it
            if session is not None:
                yield f"data: {_json.dumps({'rpbot': {'session_id': session.id}})}\n\n"
            collected = []
            t_start = time.time()
            async for chunk_line in llm_client.stream(chat_request):
                yield chunk_line
                # Collect assistant content from SSE lines
                if chunk_line.startswith("data: ") and "[DONE]" not in chunk_line:
                    try:
                        chunk_data = _json.loads(chunk_line[6:])
                        delta = chunk_data.get("choices", [{}])[0].get("delta", {}).get("content")
                        if delta:
                            collected.append(delta)
                    except Exception:
                        pass
            t_end = time.time()
            # After stream completes, persist to session
            if session is not None and session_manager is not None:
                assistant_text = "".join(collected)
                session_manager.append_exchange(
                    session.id,
                    original_user_messages,
                    ChatMessage(role="assistant", content=assistant_text),
                    context_messages=assembled_context,
                    llm_params=llm_params,
                    started_at=t_start,
                    completed_at=t_end,
                    lore_info=lore_info,
                    system_prompt=extra_sys,
                )

        return StreamingResponse(
            _stream_with_session(),
            media_type="text/event-stream",
        )

    t_start = time.time()
    response = await llm_client.complete(chat_request)
    t_end = time.time()

    # Update session with new messages + assistant reply
    assistant_content = ""
    if response.choices:
        assistant_content = response.choices[0].message.content

    if session is not None and session_manager is not None:
        session_manager.append_exchange(
            session.id,
            original_user_messages,
            ChatMessage(role="assistant", content=assistant_content),
            context_messages=assembled_context,
            llm_params=llm_params,
            started_at=t_start,
            completed_at=t_end,
            lore_info=lore_info,
            system_prompt=extra_sys,
        )

        response = response.model_copy(update={"rpbot": RpbotExtensions(session_id=session.id)})

    # Log the full exchange
    last_user_msg = next(
        (m.content for m in reversed(original_user_messages) if m.role == "user"),
        "",
    )
    user_logger.info(
        "Chat [%s/%s]: user=%r → assistant=%r (%d chars)",
        character_id,
        chat_request.user_name,
        last_user_msg[:100],
        assistant_content[:100],
        len(assistant_content),
    )

    return response

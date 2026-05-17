"""OpenAI-compatible chat endpoints.

Provides ``GET /v1/models`` and ``GET /models`` for live model discovery, and
``POST /v1/chat/completions`` and ``POST /chat/completions`` for both streaming
and non-streaming chat completions. Routes are served at both ``/v1/...`` and
without prefix for maximum compatibility with OpenAI-compatible clients
(SillyTavern, Open WebUI, etc.).

Both proxy requests to the local OpenAI-compatible LLM server via the
:class:`~rpbot.llm.LLMClient`.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from rpbot.models import ChatCompletionResponse, ChatRequest, ModelListResponse, content_as_text
from rpbot.prompt import build_prompt
from rpbot.prompt.models import CharacterCard

logger = logging.getLogger("rpbot.api.chat")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(tags=["chat"])


def _get_llm_client(request: Request):
    """Retrieve the LLMClient from app state."""
    return request.app.state.llm_client


def _apply_prompt_pipeline(
    chat_request: ChatRequest,
    character_store=None,
    lore_store=None,
    settings=None,
) -> ChatRequest:
    """Apply the character card prompt pipeline if a card is present.

    Resolves the character from either ``character_id`` (server-side lookup)
    or ``character_card`` (inline dict).  The two are mutually exclusive.
    Also collects standalone lore entries from all scopes.
    """
    if chat_request.character_id is not None and chat_request.character_card is not None:
        raise HTTPException(
            status_code=422,
            detail="Cannot provide both character_id and character_card. Use one or the other.",
        )

    card: CharacterCard | None = None

    if chat_request.character_id is not None:
        if character_store is None:
            raise HTTPException(status_code=500, detail="Character store not available.")
        try:
            card = character_store.get_card(chat_request.character_id)
        except KeyError:
            raise HTTPException(
                status_code=404,
                detail=f"Character '{chat_request.character_id}' not found.",
            ) from None
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to parse character '{chat_request.character_id}': {exc}",
            ) from None
    elif chat_request.character_card is not None:
        try:
            card = CharacterCard.model_validate(chat_request.character_card)
        except ValidationError as exc:
            err = exc.errors()[0]
            loc = ".".join(str(part) for part in err["loc"])
            raise HTTPException(
                status_code=422,
                detail=f"Invalid character_card: {err['msg']} at {loc}",
            ) from None

    if card is not None:
        card_name = card.data.name if hasattr(card.data, "name") else "?"
        user_logger.info(
            "Character resolved: id=%s, name=%s",
            chat_request.character_id or "(inline)",
            card_name,
        )
        extra_entries = (
            lore_store.collect_extra_entries(chat_request, settings=settings, character_card=card)
            if lore_store is not None
            else []
        )
        if extra_entries:
            user_logger.info("Lore injected: %d entries", len(extra_entries))
        default_sys = settings.default_system_prompt if settings else ""
        chat_request = build_prompt(
            chat_request,
            card,
            user_name=chat_request.user_name,
            default_system_prompt=default_sys,
            extra_entries=extra_entries if extra_entries else None,
        )
    return chat_request


@router.get("/models", response_model=ModelListResponse)
async def list_models(request: Request) -> ModelListResponse:
    """List available models from the local LLM server (live fetch)."""
    logger.debug("GET /v1/models requested")
    llm_client = _get_llm_client(request)
    return await llm_client.list_models()


@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(chat_request: ChatRequest, request: Request):
    """Send messages to the local LLM and get a chat completion.

    Supports both streaming (``stream: true``) and non-streaming responses.
    When streaming, returns a ``text/event-stream`` with OpenAI-format SSE
    chunks.
    """
    character_store = getattr(request.app.state, "character_store", None)
    lore_store = getattr(request.app.state, "lore_store", None)
    settings = getattr(request.app.state, "_settings", None)
    chat_request = _apply_prompt_pipeline(
        chat_request,
        character_store=character_store,
        lore_store=lore_store,
        settings=settings,
    )
    logger.info(
        "POST /v1/chat/completions — model=%s, messages=%d, stream=%s",
        chat_request.model,
        len(chat_request.messages),
        chat_request.stream,
    )
    user_logger.info(
        "Chat completions: model=%s, messages=%d, stream=%s, last_user_msg=%s",
        chat_request.model,
        len(chat_request.messages),
        chat_request.stream,
        next(
            (
                content_as_text(m.content)[:200]
                for m in reversed(chat_request.messages)
                if m.role == "user"
            ),
            None,
        ),
    )
    llm_client = _get_llm_client(request)
    if chat_request.stream:
        return StreamingResponse(
            llm_client.stream(chat_request),
            media_type="text/event-stream",
        )
    response = await llm_client.complete(chat_request)
    if response.choices:
        content = response.choices[0].message.content
        user_logger.info(
            "Chat response: model=%s, assistant=%r (%d chars)",
            response.model,
            content[:100],
            len(content),
        )
    return response

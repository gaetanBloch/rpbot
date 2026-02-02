"""OpenAI-compatible chat endpoints.

Provides ``GET /v1/models`` and ``GET /models`` for live model discovery, and
``POST /v1/chat/completions`` and ``POST /chat/completions`` for both streaming
and non-streaming chat completions. Routes are served at both ``/v1/...`` and
without prefix for maximum compatibility with OpenAI-compatible clients
(SillyTavern, Open WebUI, etc.).

Both proxy requests to the local OpenAI-compatible LLM server via the
:class:`~rpbot.llm.LLMClient`.
"""

import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from rpbot.models import ChatCompletionResponse, ChatRequest, ModelListResponse
from rpbot.prompt import build_prompt
from rpbot.prompt.models import CharacterCard

logger = logging.getLogger("rpbot.api.chat")

router = APIRouter(tags=["chat"])


def _get_llm_client(request: Request):
    """Retrieve the LLMClient from app state."""
    return request.app.state.llm_client


def _apply_prompt_pipeline(chat_request: ChatRequest) -> ChatRequest:
    """Apply the character card prompt pipeline if a card is present."""
    if chat_request.character_card is not None:
        try:
            card = CharacterCard.model_validate(chat_request.character_card)
        except ValidationError as exc:
            err = exc.errors()[0]
            loc = ".".join(str(part) for part in err["loc"])
            raise HTTPException(
                status_code=422,
                detail=f"Invalid character_card: {err['msg']} at {loc}",
            ) from None
        chat_request = build_prompt(
            chat_request,
            card,
            user_name=chat_request.user_name,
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
    chat_request = _apply_prompt_pipeline(chat_request)
    logger.info(
        "POST /v1/chat/completions — model=%s, messages=%d, stream=%s",
        chat_request.model,
        len(chat_request.messages),
        chat_request.stream,
    )
    llm_client = _get_llm_client(request)
    if chat_request.stream:
        return StreamingResponse(
            llm_client.stream(chat_request),
            media_type="text/event-stream",
        )
    return await llm_client.complete(chat_request)

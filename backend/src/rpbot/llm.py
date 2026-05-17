"""Async LLM client for local OpenAI-compatible servers.

Provides a thin wrapper around httpx that speaks the OpenAI chat completions
protocol. Designed for local servers (LM Studio, ollama, vLLM) — never
contacts the internet.

Upstream responses are parsed into Pydantic models and normalized so the
external API always returns a deterministic, spec-compliant shape — even if
the upstream server omits fields like ``id`` or ``created``.  Model listing
handles both LM Studio's rich API format (``"models"`` key, ``"key"`` as
identifier) and the standard OpenAI format (``"data"`` key, ``"id"``).
"""

import json
import logging
import time
from collections.abc import AsyncIterator
from uuid import uuid4

import httpx
from fastapi import HTTPException

from rpbot.config import Settings
from rpbot.models import (
    ChatCompletionChoice,
    ChatCompletionChunk,
    ChatCompletionChunkChoice,
    ChatCompletionChunkDelta,
    ChatCompletionResponse,
    ChatMessage,
    ChatRequest,
    CompletionUsage,
    ModelListResponse,
    ModelObject,
    content_as_text,
)

logger = logging.getLogger("rpbot.llm")
user_logger = logging.getLogger("rpbot.user")


def _generate_id() -> str:
    """Generate a chat completion ID in the ``chatcmpl-*`` format."""
    return f"chatcmpl-{uuid4().hex[:29]}"


class LLMClient:
    """Async client for a local OpenAI-compatible LLM server."""

    def __init__(self, settings: Settings) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout,
        )
        self._default_model = settings.llm_model
        self._default_max_tokens = settings.llm_max_tokens
        self._echo_mode = settings.echo_mode
        self._vision_models: set[str] = set()  # model IDs with vision capability

    def _build_payload(self, request: ChatRequest) -> dict:
        """Build the OpenAI-compatible request payload."""
        model = request.model or self._default_model
        has_vision = model in self._vision_models

        messages = []
        for msg in request.messages:
            dumped = msg.model_dump(exclude_none=True)
            # Flatten content arrays to text for non-vision models
            if isinstance(dumped["content"], list) and not has_vision:
                text = content_as_text(msg.content)
                dumped["content"] = text or "Describe what you see."
                logger.debug(
                    "Flattened content array to text for non-vision model %s",
                    model,
                )
            messages.append(dumped)

        payload: dict = {
            "model": model,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens or self._default_max_tokens,
            "stream": request.stream,
        }
        # Forward optional parameters only when set
        if request.top_p is not None:
            payload["top_p"] = request.top_p
        if request.frequency_penalty is not None:
            payload["frequency_penalty"] = request.frequency_penalty
        if request.presence_penalty is not None:
            payload["presence_penalty"] = request.presence_penalty
        if request.stop is not None:
            payload["stop"] = request.stop
        if request.n is not None:
            payload["n"] = request.n
        if request.top_k is not None:
            payload["top_k"] = request.top_k
        if request.min_p is not None:
            payload["min_p"] = request.min_p
        if request.repeat_penalty is not None:
            payload["repeat_penalty"] = request.repeat_penalty
        if request.seed is not None:
            payload["seed"] = request.seed
        if request.logit_bias is not None:
            payload["logit_bias"] = request.logit_bias
        return payload

    async def _fetch_models_response(self) -> httpx.Response:
        """Try the rich LM Studio endpoint first, fall back to OpenAI standard.

        LM Studio 0.4+ serves extended metadata (architecture, quantization,
        capabilities, etc.) at ``/api/v1/models``.  If that fails (404 or
        connection issue on a non-LM-Studio server), we fall back to the
        standard ``/v1/models`` endpoint.
        """
        try:
            response = await self._client.get("/api/v1/models")
            response.raise_for_status()
            logger.debug("Using LM Studio REST API (/api/v1/models)")
            return response
        except (httpx.HTTPStatusError, httpx.HTTPError):
            logger.debug("LM Studio REST API not available, falling back to /v1/models")

        # Standard OpenAI-compatible fallback
        response = await self._client.get("/v1/models")
        response.raise_for_status()
        return response

    async def list_models(self) -> ModelListResponse:
        """Fetch available models from the LLM server.

        Tries ``/api/v1/models`` (LM Studio rich metadata) first, then falls
        back to ``/v1/models`` (standard OpenAI).  Returns a normalized
        ``ModelListResponse`` — each upstream entry is parsed into a
        ``ModelObject`` with defaults for missing fields.

        Handles two response formats:

        - **LM Studio rich** (``/api/v1/models``): ``{"models": [...]}`` with
          ``"key"`` as the model identifier — normalized to ``"id"``.
        - **Standard OpenAI** (``/v1/models``): ``{"data": [...]}`` with
          ``"id"`` as the model identifier.
        """
        logger.debug("Fetching model list from LLM server")
        try:
            response = await self._fetch_models_response()
        except httpx.ConnectError:
            logger.error("Cannot connect to LLM server at %s", self._client.base_url)
            raise HTTPException(
                status_code=502,
                detail="Cannot connect to LLM server. Is it running?",
            ) from None
        except httpx.TimeoutException:
            logger.error("LLM server timed out fetching models")
            raise HTTPException(
                status_code=504,
                detail="LLM server timed out.",
            ) from None
        except httpx.HTTPStatusError as exc:
            logger.error("LLM server error fetching models: %s", exc.response.status_code)
            raise HTTPException(
                status_code=exc.response.status_code,
                detail=f"LLM server error: {exc.response.text}",
            ) from None

        data = response.json()
        logger.debug("Raw model list response keys: %s", list(data.keys()))

        # LM Studio rich API (/api/v1/models) uses "models" key and "key"
        # field as identifier.  Standard OpenAI (/v1/models) uses "data" key
        # and "id" field.  Normalize both into ModelObject entries.
        raw_models = data.get("data") or data.get("models") or []

        if not raw_models:
            logger.warning(
                "LLM server returned 200 but no models found (response keys: %s)",
                list(data.keys()),
            )

        normalized = []
        for m in raw_models:
            if isinstance(m, dict) and "id" not in m and "key" in m:
                m = {**m, "id": m["key"]}
            normalized.append(m)

        models = [ModelObject.model_validate(m) for m in normalized]

        # Cache vision-capable model IDs
        self._vision_models = {
            m.id
            for m in models
            if m.capabilities and m.capabilities.vision
        }
        if self._vision_models:
            logger.info(
                "Vision-capable models: %s",
                ", ".join(sorted(self._vision_models)),
            )

        logger.info("Fetched %d model(s) from LLM server", len(models))
        return ModelListResponse(data=models)

    async def complete(self, request: ChatRequest) -> ChatCompletionResponse:
        """Send messages and return a normalized ``ChatCompletionResponse``."""
        model = request.model or self._default_model
        logger.info("Sending completion request to model=%s", model)
        user_logger.info("ChatRequest payload: %s", request.model_dump_json())

        # Echo mode: return user's last message as assistant response (for E2E testing)
        if self._echo_mode:
            logger.info("Echo mode enabled — returning user message as response")
            user_content = ""
            for msg in reversed(request.messages):
                if msg.role == "user":
                    user_content = content_as_text(msg.content)
                    break
            return ChatCompletionResponse(
                id=_generate_id(),
                created=int(time.time()),
                model=model,
                choices=[
                    ChatCompletionChoice(
                        index=0,
                        message=ChatMessage(role="assistant", content=f"[Echo] {user_content}"),
                        finish_reason="stop",
                    )
                ],
                usage=CompletionUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0),
            )

        payload = self._build_payload(request)
        start = time.monotonic()
        try:
            response = await self._client.post("/v1/chat/completions", json=payload)
            response.raise_for_status()
        except httpx.ConnectError:
            logger.error("Cannot connect to LLM server for completion")
            raise HTTPException(
                status_code=502,
                detail="Cannot connect to LLM server. Is it running?",
            ) from None
        except httpx.TimeoutException:
            logger.error("LLM server timed out during completion (model=%s)", model)
            raise HTTPException(
                status_code=504,
                detail="LLM server timed out.",
            ) from None
        except httpx.HTTPStatusError as exc:
            logger.error("LLM server error during completion: %s", exc.response.status_code)
            raise HTTPException(
                status_code=exc.response.status_code,
                detail=f"LLM server error: {exc.response.text}",
            ) from None

        elapsed = time.monotonic() - start
        data = response.json()

        # Normalize upstream response into spec-compliant model
        choices = [
            ChatCompletionChoice(
                index=c.get("index", i),
                message=ChatMessage(
                    role=c["message"]["role"],
                    content=c["message"]["content"],
                ),
                finish_reason=c.get("finish_reason"),
            )
            for i, c in enumerate(data.get("choices", []))
        ]

        usage = None
        if "usage" in data:
            usage = CompletionUsage(**data["usage"])
            logger.info(
                "Completion done: model=%s, tokens=%s, latency=%.2fs",
                data.get("model", model),
                usage.total_tokens,
                elapsed,
            )
        else:
            logger.info(
                "Completion done: model=%s, latency=%.2fs",
                data.get("model", model),
                elapsed,
            )

        result = ChatCompletionResponse(
            id=data.get("id") or _generate_id(),
            created=data.get("created") or int(time.time()),
            model=data.get("model", model),
            choices=choices,
            usage=usage,
        )

        if choices:
            user_logger.info("LLM response: %s", choices[0].message.content)
        return result

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        """Send messages and yield normalized OpenAI SSE chunks.

        Each upstream chunk is parsed and re-serialized as a
        ``ChatCompletionChunk`` so every emitted line has the correct
        ``object: "chat.completion.chunk"``, valid ``choices[].delta``,
        and proper ``finish_reason``. Terminates with ``data: [DONE]``.
        """
        model = request.model or self._default_model
        logger.info("Sending stream request to model=%s", model)
        user_logger.info("ChatRequest payload (stream): %s", request.model_dump_json())

        # Echo mode: simulate streaming by yielding user's message as chunks
        if self._echo_mode:
            logger.info("Echo mode enabled — streaming user message as response")
            user_content = ""
            for msg in reversed(request.messages):
                if msg.role == "user":
                    user_content = content_as_text(msg.content)
                    break
            echo_response = f"[Echo] {user_content}"
            stream_id = _generate_id()
            stream_created = int(time.time())

            # Yield initial chunk with role
            initial_chunk = ChatCompletionChunk(
                id=stream_id,
                created=stream_created,
                model=model,
                choices=[
                    ChatCompletionChunkChoice(
                        index=0,
                        delta=ChatCompletionChunkDelta(role="assistant", content=None),
                        finish_reason=None,
                    )
                ],
            )
            yield f"data: {initial_chunk.model_dump_json()}\n\n"

            # Yield content in small chunks to simulate streaming
            chunk_size = 10
            for i in range(0, len(echo_response), chunk_size):
                content_piece = echo_response[i : i + chunk_size]
                content_chunk = ChatCompletionChunk(
                    id=stream_id,
                    created=stream_created,
                    model=model,
                    choices=[
                        ChatCompletionChunkChoice(
                            index=0,
                            delta=ChatCompletionChunkDelta(role=None, content=content_piece),
                            finish_reason=None,
                        )
                    ],
                )
                yield f"data: {content_chunk.model_dump_json()}\n\n"

            # Yield final chunk with finish_reason
            final_chunk = ChatCompletionChunk(
                id=stream_id,
                created=stream_created,
                model=model,
                choices=[
                    ChatCompletionChunkChoice(
                        index=0,
                        delta=ChatCompletionChunkDelta(role=None, content=None),
                        finish_reason="stop",
                    )
                ],
            )
            yield f"data: {final_chunk.model_dump_json()}\n\n"
            yield "data: [DONE]\n\n"
            return

        payload = self._build_payload(request)
        start = time.monotonic()
        chunk_count = 0
        first_content: str | None = None
        last_content: str | None = None
        stream_id = _generate_id()
        stream_created = int(time.time())
        upstream_id_logged = False
        try:
            async with self._client.stream(
                "POST", "/v1/chat/completions", json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data_str = line[len("data: ") :]
                    if data_str.strip() == "[DONE]":
                        yield "data: [DONE]\n\n"
                        break

                    upstream = json.loads(data_str)

                    # Log the upstream→RPBot ID mapping once per stream
                    upstream_raw_id = upstream.get("id")
                    if not upstream_id_logged and upstream_raw_id:
                        logger.debug(
                            "Stream ID mapping: upstream=%s → rpbot=%s",
                            upstream_raw_id,
                            stream_id,
                        )
                        upstream_id_logged = True

                    # Use a single consistent ID for the entire stream
                    chunk_created = upstream.get("created") or stream_created
                    chunk_model = upstream.get("model", model)

                    upstream_choices = upstream.get("choices", [])
                    normalized_choices = []
                    for uc in upstream_choices:
                        delta = uc.get("delta", {})
                        normalized_choices.append(
                            ChatCompletionChunkChoice(
                                index=uc.get("index", 0),
                                delta=ChatCompletionChunkDelta(
                                    role=delta.get("role"),
                                    content=delta.get("content"),
                                ),
                                finish_reason=uc.get("finish_reason"),
                            )
                        )

                    chunk = ChatCompletionChunk(
                        id=stream_id,
                        created=chunk_created,
                        model=chunk_model,
                        choices=normalized_choices,
                    )

                    # Track content for logging
                    for nc in normalized_choices:
                        if nc.delta.content:
                            chunk_count += 1
                            if first_content is None:
                                first_content = nc.delta.content
                            last_content = nc.delta.content

                    yield f"data: {chunk.model_dump_json()}\n\n"
        except httpx.ConnectError:
            logger.error("Cannot connect to LLM server for streaming")
            raise HTTPException(
                status_code=502,
                detail="Cannot connect to LLM server. Is it running?",
            ) from None
        except httpx.TimeoutException:
            logger.error("LLM server timed out during streaming (model=%s)", model)
            raise HTTPException(
                status_code=504,
                detail="LLM server timed out.",
            ) from None
        except httpx.HTTPStatusError as exc:
            logger.error("LLM server error during streaming: %s", exc.response.status_code)
            await exc.response.aread()
            raise HTTPException(
                status_code=exc.response.status_code,
                detail=f"LLM server error: {exc.response.text}",
            ) from None

        elapsed = time.monotonic() - start
        logger.info("Stream done: model=%s, chunks=%d, latency=%.2fs", model, chunk_count, elapsed)
        user_logger.info(
            "Stream summary: %d chunks, first=%r, last=%r",
            chunk_count,
            first_content,
            last_content,
        )

    async def close(self) -> None:
        """Close the underlying httpx client."""
        await self._client.aclose()

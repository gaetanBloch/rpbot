"""Pydantic models for the OpenAI-compatible chat API.

Defines request/response schemas that conform to the OpenAI chat completions
specification. The LLMClient parses upstream responses into these models,
normalizing any missing or non-standard fields so the external API always
returns a deterministic, spec-compliant shape.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Shared
# ---------------------------------------------------------------------------


class ContentPartText(BaseModel):
    """A text content part in a multimodal message."""

    type: Literal["text"] = "text"
    text: str


class ImageUrl(BaseModel):
    """Image URL reference for vision-capable models."""

    url: str
    detail: Literal["low", "high", "auto"] | None = None


class ContentPartImageUrl(BaseModel):
    """An image content part in a multimodal message."""

    type: Literal["image_url"] = "image_url"
    image_url: ImageUrl


# Union type for content parts
ContentPart = ContentPartText | ContentPartImageUrl

# Message content: plain string (backward compat) or content array (vision)
MessageContent = str | list[ContentPart]


def content_as_text(content: MessageContent) -> str:
    """Extract plain text from message content (string or content array)."""
    if isinstance(content, str):
        return content
    return " ".join(part.text for part in content if isinstance(part, ContentPartText)).strip()


class ChatMessage(BaseModel):
    """A single message in a conversation."""

    role: Literal["system", "user", "assistant"]
    content: MessageContent


# ---------------------------------------------------------------------------
# Chat Completions — Request
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    """Request body for ``POST /v1/chat/completions``."""

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": "Hello!"},
                    ],
                    "temperature": 0.7,
                    "top_k": 40,
                    "seed": 42,
                }
            ]
        }
    }

    messages: list[ChatMessage] = Field(min_length=1)
    model: str | None = None
    temperature: float = 0.7
    max_tokens: int | None = None
    stream: bool = False
    top_p: float | None = None
    frequency_penalty: float | None = None
    presence_penalty: float | None = None
    stop: str | list[str] | None = None
    n: int | None = None

    # Extended sampling parameters — supported by local inference servers
    top_k: int | None = None
    min_p: float | None = None
    repeat_penalty: float | None = None
    seed: int | None = None
    logit_bias: dict[str, float] | None = None

    # RPBot extensions — excluded from the payload sent to the LLM
    session_id: str | None = Field(
        default=None,
        exclude=True,
        description="Session ID for conversation history tracking. "
        "If not provided, auto-generated from character UUID + user name. "
        "Excluded from the payload sent to the LLM.",
    )
    reset_session: bool = Field(
        default=False,
        exclude=True,
        description="If true, clears the session history before processing. "
        "Excluded from the payload sent to the LLM.",
    )
    lore_ids: list[str] | None = Field(
        default=None,
        exclude=True,
        description="List of lorebook IDs to include in the prompt. "
        "Entries are loaded from the lore store and merged with character book. "
        "Excluded from the payload sent to the LLM.",
    )
    force_lore: bool = Field(
        default=False,
        exclude=True,
        description="If true, all lore entries are injected regardless of keyword matching. "
        "Overrides SillyTavern keyword-activation behavior. "
        "Excluded from the payload sent to the LLM.",
    )
    extra_system_prompt: str | None = Field(
        default=None,
        exclude=True,
        description="Additional system prompt text injected before the character context. "
        "Excluded from the payload sent to the LLM.",
    )
    character_id: str | None = Field(
        default=None,
        exclude=True,
        description="ID of a server-side character to load. "
        "Mutually exclusive with character_card. "
        "Excluded from the payload sent to the LLM.",
    )
    character_card: dict[str, Any] | None = Field(
        default=None,
        exclude=True,
        description="SillyTavern character card JSON for prompt construction. "
        "Parsed into a CharacterCard model by the prompt pipeline. "
        "Excluded from the payload sent to the LLM.",
    )
    character_overrides: dict[str, Any] | None = Field(
        default=None,
        exclude=True,
        description="Partial character data overrides (description, personality, etc.). "
        "Merged on top of the server-side character card. Session-scoped, not persisted. "
        "Excluded from the payload sent to the LLM.",
    )
    user_name: str = Field(
        default="User",
        exclude=True,
        description="User display name for macro resolution. "
        "Excluded from the payload sent to the LLM.",
    )


# ---------------------------------------------------------------------------
# Chat Completions — Non-streaming Response
# ---------------------------------------------------------------------------


class ChatCompletionChoice(BaseModel):
    """A single choice in a chat completion response."""

    index: int
    message: ChatMessage
    finish_reason: str | None = None


class CompletionUsage(BaseModel):
    """Token consumption stats returned by the LLM server."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class RpbotExtensions(BaseModel):
    """RPBot-specific extension data on chat completion responses."""

    session_id: str | None = None


class ChatCompletionResponse(BaseModel):
    """Full response from ``POST /v1/chat/completions`` (non-streaming)."""

    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: CompletionUsage | None = None
    rpbot: RpbotExtensions | None = None


# ---------------------------------------------------------------------------
# Chat Completions — Streaming Response (SSE chunks)
# ---------------------------------------------------------------------------


class ChatCompletionChunkDelta(BaseModel):
    """Delta payload inside a streaming chunk."""

    role: str | None = None
    content: str | None = None


class ChatCompletionChunkChoice(BaseModel):
    """A single choice inside a streaming chunk."""

    index: int
    delta: ChatCompletionChunkDelta
    finish_reason: str | None = None


class ChatCompletionChunk(BaseModel):
    """A single SSE chunk from a streaming chat completion."""

    id: str
    object: Literal["chat.completion.chunk"] = "chat.completion.chunk"
    created: int
    model: str
    choices: list[ChatCompletionChunkChoice]


# ---------------------------------------------------------------------------
# Models — List
# ---------------------------------------------------------------------------


class ModelQuantization(BaseModel):
    """Quantization metadata for a local model."""

    model_config = {"extra": "allow"}

    name: str | None = None
    bits_per_weight: float | None = None


class ModelCapabilities(BaseModel):
    """Capability flags for a local model."""

    model_config = {"extra": "allow"}

    vision: bool | None = None
    trained_for_tool_use: bool | None = None


class LoadedInstanceConfig(BaseModel):
    """Runtime configuration for a loaded model instance."""

    model_config = {"extra": "allow"}

    context_length: int | None = None
    eval_batch_size: int | None = None
    flash_attention: bool | None = None
    offload_kv_cache_to_gpu: bool | None = None


class LoadedInstance(BaseModel):
    """A loaded instance of a model on the inference server."""

    model_config = {"extra": "allow"}

    id: str | None = None
    config: LoadedInstanceConfig | None = None


class ModelObject(BaseModel):
    """A single model entry in the model list.

    Includes the OpenAI-standard fields (``id``, ``object``, ``created``,
    ``owned_by``) plus extended metadata from local inference servers like
    LM Studio (architecture, quantization, capabilities, etc.).  Unknown
    fields are preserved via ``extra="allow"``.
    """

    model_config = {"extra": "allow"}

    # OpenAI standard fields
    id: str
    object: Literal["model"] = "model"
    created: int = 0
    owned_by: str = "local"

    # Extended metadata (LM Studio 0.4+ and future RPBot model runner)
    type: str | None = None
    publisher: str | None = None
    key: str | None = None
    display_name: str | None = None
    architecture: str | None = None
    quantization: ModelQuantization | None = None
    size_bytes: int | None = None
    params_string: str | None = None
    loaded_instances: list[LoadedInstance] | None = None
    max_context_length: int | None = None
    format: str | None = None
    capabilities: ModelCapabilities | None = None
    description: str | None = None


class ModelListResponse(BaseModel):
    """Response from ``GET /v1/models``."""

    object: Literal["list"] = "list"
    data: list[ModelObject]

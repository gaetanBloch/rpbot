# ADR-011: OpenAI-Compatible External API

**Status:** Accepted
**Date:** 2026-02-01
**Deciders:** Project maintainers

## Context

RPBot's external API used custom paths (`/chat`, `/chat/stream`, `/chat/models`) and simplified response models that stripped away OpenAI-standard fields (`id`, `object`, `created`, `finish_reason`, full `choices` array). This made RPBot incompatible with SillyTavern, Open WebUI, and any client expecting an OpenAI-compatible API.

The LLMClient already received proper OpenAI-format responses from upstream (LM Studio) but discarded critical fields before returning them to clients.

Additionally, the model list was cached at startup and never refreshed, requiring a server restart to pick up newly loaded models.

## Decision

### OpenAI-compatible `/v1/` endpoints

Replace the custom endpoints with standard OpenAI paths:

- `GET /v1/models` — live model list (no caching)
- `POST /v1/chat/completions` — unified endpoint for both streaming (`stream: true`) and non-streaming requests

### Pydantic normalization layer

Upstream responses are parsed into strict Pydantic models (`ChatCompletionResponse`, `ChatCompletionChunk`, `ModelListResponse`). Missing fields are filled with sensible defaults:

- `id`: upstream value or `chatcmpl-{uuid}`
- `created`: upstream value or `int(time.time())`
- `object`: always the correct literal (`chat.completion`, `chat.completion.chunk`, `model`, `list`)

This ensures the external API always returns a deterministic, spec-compliant shape regardless of what upstream sends.

### Live model fetching

`GET /v1/models` proxies to the upstream LLM server on every request. Startup caching and the OpenAPI schema hack (enum injection) are removed.

### RPBot extensions preserved

`character_card` and `user_name` remain as optional fields on `ChatRequest` with `exclude=True`. Clients that don't use them see a standard OpenAI request schema. RPBot-aware clients can send character cards for prompt pipeline processing.

## Alternatives Considered

### 1. Keep custom API alongside `/v1/` (dual endpoints)

**Rejected.** v0.2.0-dev has no external consumers. Maintaining both would add complexity for no benefit.

### 2. Raw pass-through (forward upstream JSON as-is)

**Rejected.** Different LLM servers (LM Studio, ollama, vLLM) have subtle differences in their responses. The normalization layer ensures consistent behavior.

### 3. Keep startup model caching

**Rejected.** Users frequently load/unload models in LM Studio. Live fetching ensures the model list is always current.

## Consequences

### Positive

- SillyTavern, Open WebUI, and any OpenAI-compatible client can connect to RPBot
- Response shape is always deterministic and spec-compliant
- Model list always reflects current upstream state
- Simpler `app.py` — no startup model fetching, no OpenAPI schema patching

### Negative

- `GET /v1/models` adds latency (upstream round-trip on every call)
- Clients using the old `/chat` paths must update (acceptable for v0.2.0-dev)

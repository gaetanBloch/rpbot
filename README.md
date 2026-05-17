# RPBot

An AI-powered roleplay companion.

A backend service that orchestrates conversations with local LLMs ONLY, to deliver rich, contextual roleplay experiences.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
- [Project Structure](#project-structure)
- [Development](#development)
- [API Reference](#api-reference)
- [Configuration](#configuration)
- [Testing](#testing)
- [Contributing](#contributing)
- [Documentation](#documentation)
- [License](#license)

## Overview

RPBot is a FastAPI-based backend service designed to sit between client applications (TUI, web, desktop) and LLM providers. It manages conversation context, applies roleplay-specific prompt engineering, and exposes a clean REST API for multiple frontend clients.

**Current status:** v0.3.0-dev — health endpoint + OpenAI-compatible chat API (`POST /v1/chat/completions`, `GET /v1/models`, also served without `/v1` prefix) with local LLM integration. Extended sampling parameters (`top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`) forwarded to local inference servers. System prompt construction pipeline with SillyTavern-compatible character card support. File-based character store with native SillyTavern PNG/JSON format support — character discovery, retrieval, and upload endpoints (`GET /characters`, `POST /characters/upload`). Deterministic UUID identification for characters, with a dedicated character chat endpoint (`POST /v1/characters/{uuid}/chat/completions`). Standalone lorebook/world info store with SillyTavern-native format, 3-scope lore binding (global, character-bound, per-request), and CRUD endpoints. In-memory session management with deterministic session IDs, conversation history tracking, optional TTL-based expiry, session API, and message editing (`PUT /v1/sessions/{id}/messages`). Reusable system prompts store with file-based JSON storage and full CRUD API (`/system-prompts`). **TTS integration** via qwen3-tts Gradio server — voice presets, emotion control, and generation endpoints (`/v1/tts/*`). **Image generation** via ComfyUI — workflow-based generation with multiple modes (scene, character, user, both, full), prompt enhancement, and SillyTavern-compatible endpoints (`/v1/images/*`). **Vision support** — messages accept both plain text and OpenAI content arrays with `image_url` parts for vision-capable models; web UI supports image attachment via button, clipboard paste, and drag-and-drop. Built-in vanilla web UI at `/ui` — dark-themed chat interface with character selection, streaming responses, session management, conversation export/import, and settings. SillyTavern, Open WebUI, and any OpenAI-compatible client can connect directly.

### Key Design Goals

- **Multi-client support:** One backend serves terminal, web, and desktop clients
- **LLM-agnostic:** Communicate with any LLM provider via httpx (local models only)
- **Type-safe:** Pydantic v2 models for all request/response schemas and configuration
- **Developer experience:** Fast iteration with uv, Ruff, and automated git hooks

## Architecture

```md
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   TUI CLI   │  │  Web Client │  │Desktop App  │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │
       └────────────────┼────────────────┘
                        │ HTTP/REST
                  ┌─────┴─────┐
                  │  FastAPI  │
                  │  Backend  │
                  │  (rpbot)  │
                  └─────┬─────┘
                        │ httpx (async)
                  ┌─────┴─────┐
                  │   Local   │
                  │ LLMs Only │
                  └───────────┘
```

The backend follows an **app factory pattern** (`create_app()`) for testability and configuration flexibility. Routes are organized by domain in `backend/src/rpbot/api/`. Configuration is managed through environment variables with the `RPBOT_` prefix using Pydantic Settings.

For detailed architecture decisions, see [docs/adr/](docs/adr/).

## Prerequisites

Before you begin, ensure you have the following installed:

| Tool | Version | Purpose | Install |
|------|---------|---------|---------|
| **Python** | 3.12+ | Runtime | [pyenv](https://github.com/pyenv/pyenv): `pyenv install 3.12` |
| **uv** | 0.9+ | Python package manager | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| **Bun** | 1.0+ | JS runtime (commitlint) | [bun.sh](https://bun.sh/) |
| **Lefthook** | 1.0+ | Git hooks manager | `brew install lefthook` |

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/rpbot.git
cd rpbot
```

### 2. Set up Python version

The repo includes a `.python-version` file. If you use pyenv, it will automatically select Python 3.12:

```bash
python --version
# Python 3.12.x
```

### 3. Create the virtual environment and install dependencies

```bash
uv venv --python 3.12   # Create .venv/ (skip if already exists)
uv sync --all-extras     # Install runtime + dev dependencies
```

### 4. Install JS tooling (for commit linting)

```bash
bun install              # Installs @commitlint/cli and config
```

### 5. Activate git hooks

```bash
lefthook install         # Sets up pre-commit, commit-msg, and pre-push hooks
```

### 6. Verify everything works

```bash
uv run ruff check backend/           # Lint — should report zero errors
uv run ruff format --check backend/  # Format check — should report zero reformats
uv run pytest                        # Tests — should pass
```

### 7. Start the development server

```bash
uv run uvicorn rpbot.app:app --reload --host 127.0.0.1 --port 8888
```

Verify with:

```bash
curl http://127.0.0.1:8888/health
# {"status":"ok"}
```

The built-in web UI is available at `http://127.0.0.1:8888/ui` — a dark-themed chat interface with character selection, streaming responses, session management, and settings.

Interactive API documentation is available at `http://127.0.0.1:8888/docs` (Swagger UI) and `http://127.0.0.1:8888/redoc` (ReDoc).

## Project Structure

```
rpbot/
├── backend/
│   ├── src/rpbot/              # Application source package
│   │   ├── __init__.py         # Package version (__version__)
│   │   ├── app.py              # FastAPI app factory (create_app) + lifespan
│   │   ├── config.py           # Pydantic Settings (env-based config)
│   │   ├── models.py           # OpenAI-compatible request/response schemas
│   │   ├── llm.py              # Async LLM client (httpx → local OpenAI-compat API)
│   │   ├── cardparser.py       # PNG tEXt chunk + JSON character card parser
│   │   ├── characters.py       # CharacterStore — file-based character management
│   │   ├── lore.py             # LoreStore — file-based lorebook management (ST format)
│   │   ├── sessions.py         # SessionManager — in-memory conversation sessions
│   │   ├── systemprompts.py    # SystemPromptStore — file-based reusable system prompts
│   │   ├── tts.py              # TTSClient — qwen3-tts Gradio client
│   │   ├── imagen.py           # ImageGenClient — ComfyUI workflow client
│   │   ├── logging.py          # Dual-file logging setup (system + user logs)
│   │   ├── prompt/             # System prompt construction pipeline
│   │   │   ├── __init__.py     # Public API: build_prompt()
│   │   │   ├── models.py       # SillyTavern character card schemas (V1/V2/V3)
│   │   │   ├── macros.py       # MacroEngine for {{char}}, {{user}}, etc.
│   │   │   ├── worldinfo.py    # World info/lorebook keyword scanner
│   │   │   └── assembler.py    # Prompt layer composition
│   │   └── api/                # API route modules (one file per domain)
│   │       ├── __init__.py
│   │       ├── health.py       # GET /health endpoint
│   │       ├── chat.py         # /v1/models + /v1/chat/completions (also without /v1 prefix)
│   │       ├── characters.py   # GET /characters, GET /characters/{id}, POST /characters/upload
│   │       ├── character_chat.py # POST /v1/characters/{uuid}/chat/completions
│   │       ├── lore.py         # GET/POST/PUT/DELETE /lore endpoints
│   │       ├── sessions.py     # GET/PATCH/PUT/DELETE /v1/sessions endpoints
│   │       ├── systemprompts.py # GET/POST/PUT/DELETE /system-prompts endpoints
│   │       ├── tts.py          # GET/POST /v1/tts/* endpoints
│   │       └── imagen.py       # GET/POST /v1/images/* endpoints
│   └── tests/                  # Test suite
│       ├── __init__.py
│       ├── conftest.py         # Shared fixtures (app, client, mock_llm_client)
│       ├── test_health.py      # Health endpoint tests
│       ├── test_chat.py        # Chat endpoint tests
│       ├── test_llm.py         # LLM client tests
│       ├── test_config.py      # Configuration tests
│       ├── test_logging.py     # Logging system tests
│       ├── test_prompt_*.py    # Prompt pipeline tests (models, macros, worldinfo, assembler, integration)
│       ├── test_cardparser.py  # PNG/JSON character card parser tests
│       ├── test_characters.py  # Character store + API endpoint tests
│       ├── test_character_chat.py # UUID-based character chat tests
│       ├── test_lore.py        # Lorebook store + API + converter tests
│       ├── test_sessions.py    # Session manager + API + chat integration tests
│       ├── test_systemprompts.py # System prompt store + API tests
│       ├── test_tts.py         # TTS client + API endpoint tests
│       └── test_imagen.py      # ImageGen client + API endpoint tests
├── clients/                    # Frontend clients
│   ├── tui/                    # Terminal UI (planned)
│   ├── web/
│   │   └── vanilla/            # Built-in web UI (pure HTML/JS/CSS, no build step)
│   │       ├── index.html      # Single-page layout
│   │       ├── style.css       # Dark theme styling
│   │       └── app.js          # All client logic
│   └── desktop/                # Desktop application (planned)
├── docs/                       # Project documentation
│   ├── adr/                    # Architecture Decision Records
│   └── prd.md                  # Product Requirements Document
├── revisions/                  # Chronological decision/change logs
│   ├── 2026-01-31.md           # Project initialization log
│   ├── 2026-02-01.md           # OpenAI API, prompt pipeline, rich metadata, sampling params
│   └── 2026-02-02.md           # Dual routes, model list fix, character store
├── pyproject.toml              # PEP 621 project config (deps, ruff, pytest)
├── uv.lock                     # Locked dependency versions (committed)
├── lefthook.yml                # Git hooks configuration
├── commitlint.config.js        # Conventional Commits rules
├── package.json                # JS deps (commitlint only)
├── CLAUDE.md                   # AI-assisted development context
├── rules.md                    # All project conventions and standards
└── README.md                   # This file
```

## Development

### Common Commands

| Command | Description |
|---------|-------------|
| `uv run uvicorn rpbot.app:app --reload` | Start dev server with hot reload |
| `uv run pytest` | Run test suite |
| `uv run pytest --cov` | Run tests with coverage report |
| `uv run ruff check backend/` | Lint all backend code |
| `uv run ruff check --fix backend/` | Lint and auto-fix issues |
| `uv run ruff format backend/` | Format all backend code |
| `uv run ruff format --check backend/` | Check formatting without changing files |

### Adding Dependencies

```bash
# Runtime dependency
uv add <package>

# Dev-only dependency
uv add --optional dev <package>

# Sync after manual pyproject.toml edits
uv sync --all-extras
```

The `uv.lock` file is committed to git for reproducible installs across machines.

### Git Hooks (Lefthook)

Hooks run automatically — no manual action required:

| Hook | Trigger | What it does |
|------|---------|-------------|
| **pre-commit** | `git commit` | Runs `ruff check` and `ruff format --check` on staged `.py` files (parallel) |
| **commit-msg** | `git commit` | Validates commit message follows [Conventional Commits](https://www.conventionalcommits.org/) |
| **pre-push** | `git push` | Runs the full pytest suite |

### Commit Message Format

All commits must follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <description>

[optional body]

[optional footer(s)]
```

**Allowed types:** `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`

Examples:

```
feat: add session management endpoint
fix(health): handle database connection timeout
docs: update API reference with new endpoints
test: add integration tests for LLM provider
```

## API Reference

### `GET /health`

Health check endpoint. Returns the service status.

**Response:**

```json
{
  "status": "ok"
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Service is healthy |

### `GET /v1/models` (also `GET /models`)

List available models from the local LLM server. Models are fetched live on each request. Available at both `/v1/models` and `/models` for compatibility with all OpenAI-compatible clients.

**Response:**

Returns the full upstream model list with all available metadata. The response includes OpenAI-standard fields (`id`, `object`, `created`, `owned_by`) plus extended metadata from the local inference server (architecture, quantization, capabilities, loaded instances, etc.):

```json
{
  "object": "list",
  "data": [
    {
      "id": "dolphin-mistral-24b",
      "object": "model",
      "created": 0,
      "owned_by": "local",
      "type": "llm",
      "publisher": "blinkdotwav",
      "display_name": "Dolphin Mistral 24B",
      "architecture": "llama",
      "quantization": {"name": "Q8_0", "bits_per_weight": 8},
      "size_bytes": 25054780480,
      "params_string": "24B",
      "max_context_length": 32768,
      "format": "gguf",
      "capabilities": {"vision": false, "trained_for_tool_use": false},
      "loaded_instances": [
        {
          "id": "dolphin-mistral-24b",
          "config": {"context_length": 32768, "flash_attention": true}
        }
      ]
    }
  ]
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Returns OpenAI-format model list |
| `502` | Cannot connect to LLM server |
| `504` | LLM server timed out |

### `GET /characters`

List all available characters from the characters directory. Each character includes a deterministic `uuid` (generated via `uuid5`).

**Response:**

```json
[
  {
    "id": "luna_nightwhisper",
    "uuid": "a1b2c3d4-e5f6-5789-abcd-ef0123456789",
    "name": "Luna Nightwhisper",
    "filename": "luna_nightwhisper.png",
    "file_format": "png",
    "tags": ["fantasy", "elf"],
    "creator": "rpbot-user"
  }
]
```

### `GET /characters/{character_id}`

Fetch a specific character's full card data. The `character_id` is the filename stem (e.g. `luna_nightwhisper.png` → `luna_nightwhisper`). Response includes the character's `uuid`.

**Response:** Full character card data including spec version and all SillyTavern V2/V3 fields.

### `POST /characters/upload`

Upload a character card file (PNG or JSON). The file is validated before saving.

- **PNG files**: Must contain a `tEXt` chunk with embedded character card JSON (`chara` for V2, `ccv3` for V3)
- **JSON files**: Must contain a valid SillyTavern character card object

**Request:** Multipart file upload with the `file` field.

**Status codes:**

| Code | Meaning |
|------|---------|
| `201` | Character saved successfully |
| `422` | Invalid file (not a valid character card, unsupported format) |

### `POST /v1/characters/{uuid}/chat/completions`

Send messages to the LLM with a character identified by UUID. The `uuid` path parameter is a deterministic UUID from `GET /characters`. The character's card is resolved server-side and injected via the prompt pipeline.

Body-level `character_id` and `character_card` fields are ignored — the path UUID is authoritative.

**Request body:** Same as `POST /v1/chat/completions` (messages, temperature, stream, etc.).

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Successful response from LLM |
| `404` | Character UUID not found |
| `422` | Unparseable character card or validation error |
| `502` | Cannot connect to LLM server |
| `504` | LLM server timed out |

### `GET /lore`

List all available lorebooks from the lore directory.

**Response:**

```json
[
  {
    "id": "eldoria",
    "uuid": "b1c2d3e4-f5a6-5789-bcde-f01234567890",
    "name": "eldoria",
    "entry_count": 12
  }
]
```

### `GET /lore/{lore_id}`

Fetch a specific lorebook with all entries. The `lore_id` is the filename stem.

### `POST /lore/upload`

Upload a lorebook JSON file in SillyTavern's native world info format.

**Request:** Multipart file upload with the `file` field.

**Status codes:**

| Code | Meaning |
|------|---------|
| `201` | Lorebook saved successfully |
| `422` | Invalid file (not a valid lorebook JSON) |

### `PUT /lore/{lore_id}`

Replace a lorebook's content with new JSON.

### `DELETE /lore/{lore_id}`

Delete a lorebook file from disk.

### `GET /v1/sessions`

List all active sessions. Optional `?character_uuid=` query parameter to filter.

**Response:**

```json
[
  {
    "id": "d4e5f6a7-b8c9-5012-def0-123456789abc",
    "character_id": "luna",
    "character_uuid": "a1b2c3d4-e5f6-5789-abcd-ef0123456789",
    "user_name": "User",
    "message_count": 10,
    "created_at": 1706832000.0,
    "last_active": 1706832300.0
  }
]
```

### `GET /v1/sessions/{session_id}`

Get full session details including the complete message history.

### `DELETE /v1/sessions/{session_id}`

Delete a session and its conversation history.

### `PUT /v1/sessions/{session_id}/messages`

Edit a specific message in a session's conversation history.

**Request body:**

```json
{
  "message_index": 2,
  "content": "Updated message content"
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Message updated successfully |
| `404` | Session not found or message index out of range |

### `GET /system-prompts`

List all available system prompts.

**Response:**

```json
[
  {
    "id": "strict-narrator",
    "uuid": "c1d2e3f4-a5b6-5789-cdef-012345678901",
    "name": "Strict Narrator",
    "content_length": 58
  }
]
```

### `GET /system-prompts/{prompt_id}`

Get a specific system prompt by ID.

**Response:**

```json
{
  "id": "strict-narrator",
  "uuid": "c1d2e3f4-a5b6-5789-cdef-012345678901",
  "name": "Strict Narrator",
  "content": "You must always respond in third person narrative style."
}
```

### `POST /system-prompts`

Create a new system prompt. The ID is auto-generated from the name (slugified).

**Request body:**

```json
{
  "name": "Strict Narrator",
  "content": "You must always respond in third person narrative style."
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `201` | System prompt created successfully |
| `409` | System prompt with that ID already exists |
| `422` | Validation error (empty name or content) |

### `PUT /system-prompts/{prompt_id}`

Update an existing system prompt.

**Request body:**

```json
{
  "name": "Strict Narrator (Updated)",
  "content": "Always respond in third person narrative. Never break character."
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | System prompt updated successfully |
| `404` | System prompt not found |

### `DELETE /system-prompts/{prompt_id}`

Delete a system prompt.

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | System prompt deleted successfully |
| `404` | System prompt not found |

### `GET /v1/tts/status`

Get TTS service status (checks if qwen3-tts server is available).

**Response:**

```json
{
  "available": true,
  "provider": "qwen3-tts",
  "base_url": "http://localhost:7860"
}
```

### `GET /v1/tts/voices`

List available TTS voices (preset and custom).

**Response:**

```json
{
  "voices": [
    {"id": "ryan", "name": "Ryan", "language": "English", "gender": "male", "is_custom": false}
  ],
  "custom_voices": []
}
```

### `POST /v1/tts/generate`

Generate speech from text. Returns WAV audio.

**Request body:**

```json
{
  "text": "Hello, welcome to RPBot!",
  "voice": "Ryan",
  "language": "English",
  "emotion": "Speak warmly and friendly",
  "model_size": "1.7B",
  "seed": -1
}
```

**Response:** Binary WAV audio with `Content-Type: audio/wav`

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Audio generated successfully |
| `422` | Validation error (empty text) |
| `503` | TTS server unavailable |

### `GET /v1/images/status`

Get image generation service status (checks if ComfyUI server is available).

**Response:**

```json
{
  "available": true,
  "provider": "comfyui",
  "base_url": "http://localhost:8188",
  "workflows": ["zimage-turbo", "flux-dev"]
}
```

### `GET /v1/images/workflows`

List available ComfyUI workflows.

**Response:**

```json
{
  "workflows": [
    {"name": "zimage-turbo", "description": "Fast SDXL Turbo workflow"}
  ]
}
```

### `POST /v1/images/generate`

Generate an image using ComfyUI. Supports multiple generation modes.

**Request body:**

```json
{
  "prompt": "A sunset over mountains",
  "mode": "full",
  "character_name": "Luna",
  "character_appearance": "Silver hair, blue eyes",
  "user_name": "User",
  "user_appearance": "Brown hair",
  "scene_context": "Mountain meadow at dusk",
  "enhance": true,
  "width": 1024,
  "height": 1024,
  "seed": -1,
  "workflow": "zimage-turbo",
  "negative_prompt": "blurry, low quality"
}
```

**Generation modes:**

| Mode | Description |
|------|-------------|
| `scene` | Environment/setting only |
| `character` | Character appearance only |
| `user` | User persona appearance only |
| `both` | Character + user together |
| `full` | Complete scene with all elements |
| `custom` | Use prompt as-is |

**Response:**

```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "prompt_used": "Enhanced prompt text...",
  "enhanced_prompt": "Enhanced prompt text...",
  "seed": 42,
  "workflow": "zimage-turbo",
  "generation_time_ms": 1500,
  "width": 1024,
  "height": 1024
}
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Image generated successfully |
| `400` | Invalid workflow or parameters |
| `422` | Validation error |
| `503` | ComfyUI server unavailable |
| `504` | Generation timeout |

### `POST /v1/chat/completions` (also `POST /chat/completions`)

Send messages to the local LLM and get a chat completion. Supports both streaming and non-streaming responses via the `stream` field. Available at both `/v1/chat/completions` and `/chat/completions` for compatibility with all OpenAI-compatible clients.

**Request body (OpenAI-compatible):**

```json
{
  "messages": [
    {"role": "user", "content": "Hello!"}
  ],
  "temperature": 0.7,
  "max_tokens": 2048,
  "stream": false,
  "user_name": "Traveler",
  "character_card": {
    "spec": "chara_card_v2",
    "spec_version": "2.0",
    "data": {
      "name": "Elara",
      "description": "{{char}} is an elven mage.",
      "personality": "Wise and patient.",
      "scenario": "{{user}} enters the tower.",
      "system_prompt": "{{original}}\nYou are {{char}}.",
      "post_history_instructions": "Stay in character."
    }
  }
}
```

**Vision support:** Message `content` accepts both a plain string and an OpenAI content array for vision-capable models: `"content": [{"type": "text", "text": "What's this?"}, {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}]`. The prompt pipeline and session manager handle both formats transparently.

The `character_id`, `character_card`, and `user_name` fields are RPBot extensions (optional). Use `character_id` to load a server-side character by filename stem (e.g. `"character_id": "luna_nightwhisper"`), or `character_card` to pass an inline card dict. These are mutually exclusive (422 if both set). When provided, the prompt pipeline assembles a system prompt from the character card data with SillyTavern-compatible macro resolution. These fields are not sent to the LLM. Additional optional fields: `top_p`, `frequency_penalty`, `presence_penalty`, `stop`, `n`, `top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`. The extended sampling parameters (`top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`) are supported by local inference servers (LM Studio, ollama, vLLM) and are forwarded as-is when set.

**Response (non-streaming, OpenAI-compatible):**

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1700000000,
  "model": "default",
  "choices": [
    {
      "index": 0,
      "message": {"role": "assistant", "content": "Hi there!"},
      "finish_reason": "stop"
    }
  ],
  "usage": {"prompt_tokens": 15, "completion_tokens": 10, "total_tokens": 25}
}
```

**Response (streaming, `"stream": true`):** `text/event-stream` with OpenAI-format chunks:

```
data: {"id":"chatcmpl-abc","object":"chat.completion.chunk","created":1700000000,"model":"default","choices":[{"index":0,"delta":{"role":"assistant"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc","object":"chat.completion.chunk","created":1700000000,"model":"default","choices":[{"index":0,"delta":{"content":"Hi"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc","object":"chat.completion.chunk","created":1700000000,"model":"default","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

**Status codes:**

| Code | Meaning |
|------|---------|
| `200` | Successful response from LLM |
| `422` | Validation error (empty messages, invalid role, etc.) |
| `502` | Cannot connect to LLM server |
| `504` | LLM server timed out |

Auto-generated OpenAPI documentation is available when the server is running:

- **Swagger UI:** `http://127.0.0.1:8888/docs`
- **ReDoc:** `http://127.0.0.1:8888/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8888/openapi.json`

## Configuration

RPBot uses environment variables with the `RPBOT_` prefix, managed by [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/).

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `RPBOT_DEBUG` | `bool` | `false` | Enable debug mode |
| `RPBOT_HOST` | `str` | `127.0.0.1` | Server bind address |
| `RPBOT_PORT` | `int` | `8888` | Server bind port |
| `RPBOT_CHARACTERS_DIR` | `str` | `~/rpbot/characters` | Character card files directory (supports `~`) |
| `RPBOT_LORE_DIR` | `str` | `~/rpbot/lore` | Lorebook JSON files directory (supports `~`) |
| `RPBOT_GLOBAL_LORE` | `str` | *(empty)* | Comma-separated lore IDs always active for all chats |
| `RPBOT_SYSTEM_PROMPTS_DIR` | `str` | `~/rpbot/system-prompts` | System prompt JSON files directory (supports `~`) |
| `RPBOT_SESSION_TTL` | `int` | `0` | Session expiry in seconds (0 = no expiry) |
| `RPBOT_SESSION_CLEANUP_INTERVAL` | `int` | `300` | Seconds between expired session cleanup runs |
| `RPBOT_LLM_BASE_URL` | `str` | `http://localhost:1234` | Local LLM server URL |
| `RPBOT_LLM_MODEL` | `str` | `default` | Model name in LLM server |
| `RPBOT_LLM_TIMEOUT` | `float` | `120.0` | LLM request timeout (seconds) |
| `RPBOT_LLM_MAX_TOKENS` | `int` | `2048` | Default max response tokens |
| `RPBOT_LOG_LEVEL` | `str` | `DEBUG` | Logging level (DEBUG, INFO, WARNING, etc.) |
| `RPBOT_LOG_DIR` | `str` | `~/rpbot/logs` | Directory for log files (supports `~`) |
| `RPBOT_LOG_MAX_BYTES` | `int` | `10485760` | Max system log file size before rotation (bytes) |
| `RPBOT_LOG_BACKUP_COUNT` | `int` | `30` | Number of rotated log files to keep |
| `RPBOT_ECHO_MODE` | `bool` | `false` | Echo user messages instead of calling LLM (for testing) |
| `RPBOT_TTS_BASE_URL` | `str` | `http://localhost:7860` | qwen3-tts Gradio server URL |
| `RPBOT_TTS_MODEL_SIZE` | `str` | `1.7B` | TTS model size (0.6B, 1.5B, 1.7B) |
| `RPBOT_COMFYUI_BASE_URL` | `str` | `http://localhost:8188` | ComfyUI server URL |
| `RPBOT_COMFYUI_WORKFLOW` | `str` | `zimage-turbo` | Default workflow name |
| `RPBOT_COMFYUI_WORKFLOW_DIR` | `str` | `~/rpbot/workflows` | Directory with workflow JSON files |
| `RPBOT_IMAGEN_AUTO_ENHANCE` | `bool` | `true` | Auto-enhance prompts via LLM |

You can set these in a `.env` file at the project root (`.env` is gitignored):

```env
RPBOT_DEBUG=true
RPBOT_HOST=0.0.0.0
RPBOT_PORT=9000
RPBOT_LLM_BASE_URL=http://localhost:1234
RPBOT_LLM_MODEL=my-local-model
RPBOT_LOG_LEVEL=INFO
RPBOT_LOG_DIR=~/rpbot/logs
```

## Testing

Tests live in `backend/tests/` and use pytest with pytest-asyncio.

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run with coverage
uv run pytest --cov

# Run a specific test file
uv run pytest backend/tests/test_health.py

# Run a specific test
uv run pytest backend/tests/test_health.py::test_health_returns_ok
```

### Test Architecture

- **Fixtures** are defined in `conftest.py` files at each test directory level
- **`app` fixture** creates a fresh FastAPI instance via `create_app()` for each test
- **`client` fixture** wraps the app in a `TestClient` for synchronous HTTP testing, with the LLM client replaced by a mock
- **`mock_llm_client` fixture** provides an `AsyncMock` of `LLMClient` so tests don't need a running LLM server
- **Async mode** is set to `auto` — async test functions are detected automatically without `@pytest.mark.asyncio`

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Make your changes and ensure all checks pass:

   ```bash
   uv run ruff check backend/
   uv run ruff format --check backend/
   uv run pytest
   ```

4. Commit using Conventional Commits format
5. Push and open a Pull Request

See [rules.md](rules.md) for detailed coding standards, naming conventions, and project rules.

## Documentation

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | This file — getting started, usage, contributing |
| [CLAUDE.md](CLAUDE.md) | AI-assisted development context and project overview |
| [rules.md](rules.md) | All coding standards, conventions, and project rules |
| [docs/prd.md](docs/prd.md) | Product Requirements Document |
| [docs/adr/](docs/adr/) | Architecture Decision Records |
| [revisions/](revisions/) | Chronological logs of decisions and changes |

## License

This project is licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

```txt
Copyright 2026 RPBot Contributors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

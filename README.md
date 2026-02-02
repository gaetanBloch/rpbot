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

**Current status:** v0.2.0-dev — health endpoint + OpenAI-compatible chat API (`POST /v1/chat/completions`, `GET /v1/models`, also served without `/v1` prefix) with local LLM integration. Extended sampling parameters (`top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`) forwarded to local inference servers. System prompt construction pipeline with SillyTavern-compatible character card support. SillyTavern, Open WebUI, and any OpenAI-compatible client can connect directly. Session management and client implementations are planned.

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
│   │       └── chat.py         # /v1/models + /v1/chat/completions (also without /v1 prefix)
│   └── tests/                  # Test suite
│       ├── __init__.py
│       ├── conftest.py         # Shared fixtures (app, client, mock_llm_client)
│       ├── test_health.py      # Health endpoint tests
│       ├── test_chat.py        # Chat endpoint tests
│       ├── test_llm.py         # LLM client tests
│       ├── test_config.py      # Configuration tests
│       ├── test_logging.py     # Logging system tests
│       ├── test_prompt_*.py    # Prompt pipeline tests (models, macros, worldinfo, assembler, integration)
├── clients/                    # Frontend clients (planned)
│   ├── tui/                    # Terminal UI
│   ├── web/                    # Web client
│   └── desktop/                # Desktop application
├── docs/                       # Project documentation
│   ├── adr/                    # Architecture Decision Records
│   └── prd.md                  # Product Requirements Document
├── revisions/                  # Chronological decision/change logs
│   ├── 2026-01-31.md           # Project initialization log
│   ├── 2026-02-01.md           # OpenAI API, prompt pipeline, rich metadata, sampling params
│   └── 2026-02-02.md           # Dual routes, model list fix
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

The `character_card` and `user_name` fields are RPBot extensions (optional). When provided, the prompt pipeline assembles a system prompt from the character card data with SillyTavern-compatible macro resolution. These fields are not sent to the LLM. Additional optional fields: `top_p`, `frequency_penalty`, `presence_penalty`, `stop`, `n`, `top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`. The extended sampling parameters (`top_k`, `min_p`, `repeat_penalty`, `seed`, `logit_bias`) are supported by local inference servers (LM Studio, ollama, vLLM) and are forwarded as-is when set.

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
| `RPBOT_LLM_BASE_URL` | `str` | `http://localhost:1234` | Local LLM server URL |
| `RPBOT_LLM_MODEL` | `str` | `default` | Model name in LLM server |
| `RPBOT_LLM_TIMEOUT` | `float` | `120.0` | LLM request timeout (seconds) |
| `RPBOT_LLM_MAX_TOKENS` | `int` | `2048` | Default max response tokens |
| `RPBOT_LOG_LEVEL` | `str` | `DEBUG` | Logging level (DEBUG, INFO, WARNING, etc.) |
| `RPBOT_LOG_DIR` | `str` | `~/rpbot/logs` | Directory for log files (supports `~`) |
| `RPBOT_LOG_MAX_BYTES` | `int` | `10485760` | Max system log file size before rotation (bytes) |
| `RPBOT_LOG_BACKUP_COUNT` | `int` | `30` | Number of rotated log files to keep |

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

# RPBot — Product Requirements Document

**Version:** 0.3.2-dev
**Date:** 2026-02-03
**Status:** Draft

---

## 0. Unbreakable Runtime Rules for the app

This is a local only application (for high performance machines), so it cannot have any dependencies on external services accessed through the internet network (e.g. cloud storage, databases, etc.), and can fully work without anything else on any performant, no-internet, no-network machine.

## 1. Vision

RPBot is an AI-powered roleplay companion that provides rich, contextual, and immersive roleplay experiences through natural language conversation. It acts as a backend orchestration layer between users and LLM providers, managing conversation state, character context, and prompt engineering to deliver consistent, high-quality roleplay interactions.

## 2. Problem Statement

Interacting with LLMs for roleplay currently requires:

- Manual prompt engineering for each conversation
- No persistent session or character memory across interactions
- Direct coupling to a single LLM provider's API and interface
- No separation between the conversation interface and the AI orchestration logic

RPBot solves this by providing a dedicated backend that handles prompt construction, session management, and LLM communication, while exposing a clean API for multiple client interfaces.

## 3. User Personas

### 3.1 Self-Hoster

- Wants to run RPBot on their own infrastructure
- Expects clear deployment documentation
- Always uses local LLM models (LMstudio priority, then ollama, vLLM, etc.) instead of cloud APIs
- Always uses local image generation models (ComfyUI priority, then Stable Diffusion, etc.) instead of cloud APIs
- Always uses local TTS models (Qwen3-tts application priority, can test with kokoro, chatterbox etc.) instead of cloud APIs
- Values privacy and data control
- Also uses SillyTavern so everything is compatible.

### 3.2 Developer / Contributor

- Wants to build custom clients or extend the backend
- Expects clean API documentation (OpenAPI/Swagger)
- Values type safety, test coverage, and clear project conventions
- May contribute new features, LLM integrations, or client implementations

## 4. Goals

### 4.1 MVP Goals (v0.1 - Done)

- [x] Project scaffolding with full dev tooling
- [x] Health check endpoint with test
- [x] CI-ready linting, formatting, and testing pipeline
- [x] Documentation: README, ADRs, PRD, coding standards

### 4.2 Short-Term Goals (v0.2–0.3 - Current)

- [x] LLM provider integration (local OpenAI-compatible servers) via httpx
- [x] Basic conversation endpoint (`POST /v1/chat/completions`)
- [x] Streaming response support (SSE via `POST /v1/chat/completions` with `stream: true`)
- [x] Basic error handling (connection errors, timeouts → clear HTTP status codes)
- [x] OpenAI-compatible external API (`/v1/chat/completions`, `/v1/models`)
- [x] Session management (in-memory, then persistent)
- [x] Character/persona definition system
- [x] System prompt construction pipeline
- [ ] Lore/World Info library (SillyTavern-compatible)
- [ ] Memory system (short-term and long-term)
- [ ] Message editing
- [ ] Conversation export/import
- [ ] Conversation history
- [ ] Character memory and context window management
- [ ] Voice integration (TTS/STT)
- [ ] Image generation (ComfyUI)
- [ ] SillyTavern extension compatibility
- [ ] Many other missing we mentionned (talking to you here Claude)

### 4.3 Medium-Term Goals (v0.4–0.6)

- [ ] Rate limiting
- [ ] Database integration (conversation history persistence)
- [ ] Authentication and user management
- [ ] TUI client (terminal-based interface)
- [x] Web client (browser-based interface) — vanilla HTML/JS/CSS at `/ui`
- [ ] Character memory and context window management
- [ ] Multiple LLM backend support (provider abstraction layer)
- [ ] Docker containerization and deployment guide

### 4.4 Long-Term Goals (v1.0+)

- [ ] Desktop client (Electron/Tauri)
- [ ] Plugin system for custom behaviors
- [ ] Multi-character scenes and group conversations

## 5. Features

### 5.1 Core Backend Features

| Feature | Description | Priority |
|---------|-------------|----------|
| Health endpoint | `GET /health` returns service status | P0 (done) |
| Chat endpoint | `POST /v1/chat/completions` sends messages, returns LLM response | P0 (done) |
| Chat streaming | `POST /v1/chat/completions` with `stream: true` streams response via SSE | P1 (done) |
| LLM abstraction | Provider-agnostic interface for local OpenAI-compatible models | P0 (done) |
| Model discovery | `GET /v1/models` (also `/models`) lists available models (live fetch, LM Studio rich metadata normalized) | P1 (done) |
| OpenAI-compatible API | `/v1/chat/completions` + `/v1/models` (also without `/v1` prefix) — standard OpenAI format | P0 (done) |
| Session management | In-memory conversation history per character+user pair with optional TTL, cleanup | P0 (done) |
| Standalone lorebooks | File-based world info store with SillyTavern format, 3-scope binding (global, character, request) | P1 (done) |
| Character definitions | File-based character store with SillyTavern PNG/JSON format, discovery/upload API | P1 (done) |
| Streaming responses | SSE for token-by-token output | P1 (done) |
| Reusable system prompts | File-based system prompt store with CRUD API (`/system-prompts`) | P1 (done) |
| Message editing | Edit conversation history messages via `PUT /v1/sessions/{id}/messages` | P1 (done) |
| Conversation export/import | Export/import chat history as JSON (UI feature) | P1 (done) |
| Conversation history | Persist and retrieve past conversations | P1 |
| Authentication | API key or JWT-based access control | P2 |
| Rate limiting | Per-user/per-session request throttling | P2 |

### 5.2 Client Features (Future)

| Feature | Client | Priority |
|---------|--------|----------|
| Interactive chat | TUI | P1 |
| Character selection | TUI, Web | P1 |
| Conversation history browser | Web | P2 |
| Settings panel | Web, Desktop | P2 |
| Real-time streaming display | All clients | P1 |

## 6. Non-Functional Requirements

### 6.1 Performance

- API response latency should be dominated by LLM provider response time, not backend overhead
- Backend should handle concurrent sessions without blocking (async I/O)
- Target: <50ms backend overhead per request (excluding LLM latency)

### 6.2 Reliability

- Health endpoint available for monitoring and load balancer health checks
- Graceful error handling for LLM provider failures (timeouts, rate limits, errors)
- No data loss on unexpected shutdown (conversation state persisted)

### 6.3 Security

- No secrets in source code (env-based configuration via Pydantic Settings)
- Input validation on all API endpoints (Pydantic models)
- CORS configuration for web client
- Authentication before any data-accessing endpoint (future)

### 6.4 Developer Experience

- All code passes lint and format checks (Ruff)
- Tests run in <10 seconds for the core suite
- New developers can go from clone to running server in under 5 minutes
- OpenAPI docs auto-generated and always up to date

### 6.5 Observability

- [x] Dual-file logging system (system log + user data log) with rotation and gzip compression
- [ ] Structured logging (JSON format for production)
- [ ] Request tracing (correlation IDs)
- [ ] Metrics endpoint for monitoring

## 7. Technical Constraints

| Constraint | Detail |
|------------|--------|
| Runtime | Python 3.12+ |
| Framework | FastAPI + Uvicorn |
| Package manager | uv |
| LLM communication | httpx (async HTTP client) with local OpenAI-compatible servers ONLY |
| Configuration | Environment variables with `RPBOT_` prefix |
| Type safety | Pydantic v2 for all data models |
| Testing | pytest with >80% coverage target (once features exist) |

## 8. Success Metrics

| Metric | Target | How measured |
|--------|--------|-------------|
| Test coverage | >80% (post-MVP) | pytest-cov |
| Lint compliance | 0 errors | Ruff in CI |
| API response overhead | <50ms (excl. LLM) | Benchmarking |
| Setup time | <5 min from clone | Manual testing |
| Supported LLM providers | Local only (LM Studio, ollama, vLLM) | Feature checklist |

## 9. SillyTavern Parity Roadmap

RPBot aims for full SillyTavern extension parity using **local-only** services (no cloud dependencies).

### Phase 1: Core RP Features (v0.3)

| Feature | Description | Priority |
|---------|-------------|----------|
| Swipes | Generate alternate responses, arrow key navigation | P1 |
| Message branching | Create conversation branches/checkpoints | P1 |
| Chat persistence | Save/load chats as JSON files (beyond in-memory sessions) | P1 |
| User personas | User profile with name, age, appearance, job, description | P1 |
| Regex transforms | Output cleanup with named groups (client-side) | P2 |

### Phase 2: TTS Integration (v0.3.1) ✓ DONE

**Stack:** qwen3-tts (local), extensible for orpheus/kokoro/edge-tts

| Feature | Description | Priority | Status |
|---------|-------------|----------|--------|
| TTS endpoint | `POST /v1/tts/generate` — text → audio | P1 | ✓ Done |
| TTS status | `GET /v1/tts/status` — check availability | P1 | ✓ Done |
| Voice listing | `GET /v1/tts/voices` — list preset/custom voices | P1 | ✓ Done |
| Emotion control | Per-generation emotion/style parameters | P2 | ✓ Done |
| Voice cloning | Upload voice samples, create custom voices | P1 | ⏳ Partial (API ready) |
| Autoplay | Setting to auto-play TTS after each response | P2 | ⏳ UI pending |
| Voice mapping | Map characters to specific voices | P2 | ⏳ UI pending |

**Configuration:**
- `RPBOT_TTS_BASE_URL` — qwen3-tts Gradio server URL (default: `http://localhost:7860`)
- `RPBOT_TTS_MODEL_SIZE` — Model size: 0.6B, 1.5B, 1.7B (default: `1.7B`)

### Phase 3: Image Generation (v0.3.2) ✓ DONE

**Stack:** ComfyUI + zImage Turbo (local), workflow-based generation

| Feature | Description | Priority | Status |
|---------|-------------|----------|--------|
| ImageGen endpoint | `POST /v1/images/generate` — prompt → image | P1 | ✓ Done |
| ImageGen status | `GET /v1/images/status` — check availability | P1 | ✓ Done |
| Workflow listing | `GET /v1/images/workflows` — list available workflows | P1 | ✓ Done |
| ComfyUI integration | Send prompt to ComfyUI workflow | P1 | ✓ Done |
| Generation modes | scene, character, user, both, full, custom | P2 | ✓ Done |
| Prompt enhancer | LLM-based prompt transformation before img gen | P1 | ⏳ Template ready, LLM call pending |
| Context-aware gen | Generate based on conversation scene | P1 | ✓ Done |
| Inline display | Show generated images in chat | P1 | ⏳ UI pending |

**Configuration:**
- `RPBOT_COMFYUI_BASE_URL` — ComfyUI server URL (default: `http://localhost:8188`)
- `RPBOT_COMFYUI_WORKFLOW` — Default workflow name (default: `zimage-turbo`)
- `RPBOT_COMFYUI_WORKFLOW_DIR` — Workflow JSON files directory (default: `~/rpbot/workflows`)
- `RPBOT_IMAGEN_AUTO_ENHANCE` — Auto-enhance prompts via LLM (default: `true`)

### Phase 4: Advanced Features (v0.4)

| Feature | Description | Priority |
|---------|-------------|----------|
| Group chats | Multi-character conversations with activation strategies | P1 |
| Vector storage | Semantic long-term memory (ChromaDB local) | P2 |
| Timeline visualization | Visual chat history navigation | P2 |
| Ambient sounds | Background music/sounds per character | P3 |

### Phase 5: Polish (v0.5)

| Feature | Description | Priority |
|---------|-------------|----------|
| Speech recognition | Voice input (whisper.cpp local) | P2 |
| Visual novel mode | Character sprites, letterbox, focus mode | P2 |
| Push notifications | Browser notifications for responses | P3 |
| Auto-translation | Multi-language support | P3 |

## 10. Out of Scope (for now)

- Mobile clients (iOS/Android)
- Fine-tuning or training custom models
- Multi-tenancy / SaaS hosting
- Payment/subscription system
- Content moderation (beyond LLM provider built-in moderation)
- Cloud-based services (all features must work offline)

## 11. Open Questions

1. **Database choice:** SQLite (simple, embedded) vs PostgreSQL (scalable) for conversation history?
2. **Auth strategy:** API keys (simple) vs JWT (stateless) vs OAuth (third-party)?
3. **Character format:** YAML files on disk vs database-stored vs both? *(Answered: SillyTavern-native PNG/JSON) and will be backed by persistent storage*
4. **Streaming protocol:** Server-Sent Events (simpler) vs WebSocket (bidirectional)? *(Answered: SSE via POST body)*
5. **Deployment target:** Docker Compose (self-host) vs cloud platform (managed)?
6. **TTS latency:** Acceptable delay for voice generation? Streaming TTS?
7. **Image generation:** Queue system for long-running ComfyUI workflows?

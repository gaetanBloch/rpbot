# RPBot — Product Requirements Document

**Version:** 0.2.0-dev
**Date:** 2026-02-02
**Status:** Draft

---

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

### 3.1 Roleplay Enthusiast (End User)

- Wants immersive, consistent character interactions
- Expects characters to remember context and maintain personality
- May use different devices/interfaces (terminal, web, desktop)
- Values low latency and natural-feeling conversation flow

### 3.2 Developer / Contributor

- Wants to build custom clients or extend the backend
- Expects clean API documentation (OpenAPI/Swagger)
- Values type safety, test coverage, and clear project conventions
- May contribute new features, LLM integrations, or client implementations

### 3.3 Self-Hoster

- Wants to run RPBot on their own infrastructure
- Expects clear deployment documentation
- May want to use local LLM models (ollama, vLLM) instead of cloud APIs
- Values privacy and data control

## 4. Goals

### 4.1 MVP Goals (v0.1 — Current)

- [x] Project scaffolding with full dev tooling
- [x] Health check endpoint with test
- [x] CI-ready linting, formatting, and testing pipeline
- [x] Documentation: README, ADRs, PRD, coding standards

### 4.2 Short-Term Goals (v0.2–0.3)

- [x] LLM provider integration (local OpenAI-compatible servers) via httpx
- [x] Basic conversation endpoint (`POST /v1/chat/completions`)
- [x] Streaming response support (SSE via `POST /v1/chat/completions` with `stream: true`)
- [x] Basic error handling (connection errors, timeouts → clear HTTP status codes)
- [x] OpenAI-compatible external API (`/v1/chat/completions`, `/v1/models`)
- [x] Session management (in-memory, then persistent)
- [x] Character/persona definition system
- [x] System prompt construction pipeline
- [ ] Rate limiting

### 4.3 Medium-Term Goals (v0.4–0.6)

- [ ] Database integration (conversation history persistence)
- [ ] Authentication and user management
- [ ] TUI client (terminal-based interface)
- [x] Web client (browser-based interface) — vanilla HTML/JS/CSS at `/ui`
- [ ] Character memory and context window management
- [ ] Multiple LLM backend support (provider abstraction layer)
- [ ] Docker containerization and deployment guide

### 4.4 Long-Term Goals (v1.0+)

- [ ] Desktop client (Electron/Tauri)
- [ ] Local LLM support (ollama, vLLM integration)
- [ ] Plugin system for custom behaviors
- [ ] Multi-character scenes and group conversations
- [ ] Voice integration (TTS/STT)
- [ ] CI/CD with automated releases and changelog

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
| LLM communication | httpx (async HTTP client) |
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

## 9. Out of Scope (for now)

- Mobile clients (iOS/Android)
- Fine-tuning or training custom models
- Multi-tenancy / SaaS hosting
- Payment/subscription system
- Content moderation (beyond LLM provider built-in moderation)

## 10. Open Questions

1. **Database choice:** SQLite (simple, embedded) vs PostgreSQL (scalable) for conversation history?
2. **Auth strategy:** API keys (simple) vs JWT (stateless) vs OAuth (third-party)?
3. **Character format:** YAML files on disk vs database-stored vs both?
4. **Streaming protocol:** Server-Sent Events (simpler) vs WebSocket (bidirectional)?
5. **Deployment target:** Docker Compose (self-host) vs cloud platform (managed)?

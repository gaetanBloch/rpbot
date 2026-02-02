# ADR-002: Use FastAPI as Web Framework

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

RPBot needs a web framework to expose REST API endpoints for client applications. The framework must support:

- Async request handling (LLM API calls are I/O-bound)
- Automatic request/response validation
- OpenAPI documentation generation
- WebSocket support (for future streaming responses)

## Decision

Use **FastAPI** with **Uvicorn** as the ASGI server.

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **FastAPI + Uvicorn** (chosen) | Native async, Pydantic integration, auto OpenAPI docs, WebSocket support | Relatively young (though now mature), Starlette abstraction layer |
| Flask | Massive ecosystem, simple, well-known | Sync by default, no native Pydantic, manual OpenAPI setup |
| Django + DRF | Batteries-included, ORM, admin | Heavy for an API service, async support is bolted-on, complex for our use case |
| Litestar | Modern, performant, native OpenAPI | Smaller community, fewer tutorials and Stack Overflow answers |
| aiohttp | Low-level async, flexible | No Pydantic integration, manual validation, no auto docs |

## Consequences

### Positive

- **Pydantic-native:** Request/response models are Pydantic classes — single source of truth for validation and serialization
- **Auto-generated docs:** Swagger UI (`/docs`) and ReDoc (`/redoc`) available with zero configuration
- **Async-first:** All endpoints are `async def` by default, ideal for I/O-bound LLM calls
- **Dependency injection:** Built-in DI system for shared resources (DB connections, settings)
- **WebSocket support:** Ready for future streaming LLM responses
- **Uvicorn:** High-performance ASGI server with HTTP/2, auto-reload in development

### Negative

- Starlette is an abstraction layer — debugging may require understanding Starlette internals
- FastAPI's `Depends()` system has a learning curve for newcomers

### Notes

- The `uvicorn[standard]` extra installs `uvloop` (faster event loop) and `httptools` (faster HTTP parsing)
- We use Uvicorn directly, not Gunicorn + Uvicorn workers — single-process is sufficient for development; production deployment will be addressed separately

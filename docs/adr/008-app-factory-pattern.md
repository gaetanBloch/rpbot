# ADR-008: Use App Factory Pattern

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

FastAPI applications can be structured in two ways:

1. **Module-level singleton:** `app = FastAPI()` at module top level
2. **Factory function:** `def create_app() -> FastAPI` that returns a configured instance

The choice affects testability, configuration flexibility, and import behavior.

## Decision

Use the **app factory pattern**: a `create_app()` function in `backend/src/rpbot/app.py` that constructs and returns a fully configured FastAPI instance. A module-level `app = create_app()` is also provided for Uvicorn's `module:attribute` convention.

```python
def create_app() -> FastAPI:
    application = FastAPI(title="RPBot", version=__version__)
    application.include_router(health_router)
    return application

# Module-level instance for `uvicorn rpbot.app:app`
app = create_app()
```

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Factory function** (chosen) | Multiple instances (testing), configurable, no import side effects | Slightly more code |
| Module-level singleton | Simpler, common in tutorials | Hard to test in isolation, global state, import side effects |

## Consequences

### Positive

- **Test isolation:** Each test creates a fresh `FastAPI()` instance — no shared state between tests
- **Configuration flexibility:** Factory can accept parameters (e.g., `create_app(settings=test_settings)`) for different environments
- **No import side effects:** Importing `rpbot.app` doesn't start database connections or open files
- **Multiple instances:** Can run multiple app instances with different configs in the same process (useful for testing)

### Negative

- Slightly more boilerplate than a bare `app = FastAPI()`
- Must keep the module-level `app = create_app()` in sync for Uvicorn compatibility

### Notes

- The `conftest.py` fixture uses `create_app()` directly — each test gets a clean app
- Future middleware (auth, CORS, etc.) will be added inside `create_app()`
- When Settings grows, the factory will accept a `Settings` parameter for dependency injection

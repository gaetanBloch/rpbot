# ADR-001: Use Python 3.12 as Runtime

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

RPBot needs a runtime language that supports:

- Async I/O for concurrent LLM API calls
- A mature ecosystem of ML/AI libraries (transformers, langchain, etc.)
- Strong typing support for API contracts
- Wide contributor familiarity

Python 3.12 was the latest stable release at project inception (3.13 was available but newer).

## Decision

Use **Python 3.12** as the minimum required runtime version.

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Python 3.12** (chosen) | Stable, broad library support, f-string improvements, `type` statement | Not the absolute latest |
| Python 3.13 | Newest features, free-threaded experimental mode | Some ML libraries lag on 3.13 support; free-threading is experimental |
| Python 3.11 | Wider compat | Misses 3.12 perf improvements (~5% faster), no `type` statement |
| TypeScript/Node | Strong typing, npm ecosystem | Weaker ML library ecosystem, different async model |
| Rust | Performance, safety | Steep learning curve, slower iteration for API prototyping |

## Consequences

### Positive

- Access to Python 3.12 features: improved f-strings, `type` keyword, performance gains
- All major ML/AI libraries (transformers, langchain, llama-index) fully support 3.12
- pyenv makes version management straightforward for contributors
- Large contributor pool familiar with Python

### Negative

- Cannot use Python 3.13 experimental features (free-threading, JIT)
- GIL limits true CPU parallelism (mitigated by async I/O for our use case)

### Risks

- When 3.13 matures and libraries catch up, we may want to bump the minimum version
- `.python-version` file assumes contributors use pyenv — alternatives (asdf, mise) also support this file format

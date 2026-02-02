# ADR-003: Use uv as Package Manager

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

Python package management has historically been fragmented (pip, pipenv, poetry, pdm, conda). The project needs a tool that:

- Reads `pyproject.toml` natively (PEP 621 compliance)
- Produces a lock file for reproducible installs
- Is fast enough for a good developer experience
- Handles virtual environment creation

## Decision

Use **uv** as the sole Python package manager. The `uv.lock` file is committed to git.

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **uv** (chosen) | 10-100x faster than pip, PEP 621 native, lock file, venv management, single binary | Relatively new (Astral, 2024), rapid evolution |
| Poetry | Mature, large community, lock file | Custom `[tool.poetry]` format (not PEP 621), slower resolution |
| pip + pip-tools | Simple, universal | Manual venv management, slower, no PEP 621 project metadata |
| PDM | PEP 621 native, mature | Smaller community than Poetry, slower than uv |
| Conda | ML ecosystem integration | Heavy, different packaging model, not PEP 621 |

## Consequences

### Positive

- **Speed:** `uv sync` resolves and installs dependencies in seconds, not minutes
- **PEP 621:** Project metadata lives in standard `[project]` table — no vendor lock-in
- **Lock file:** `uv.lock` ensures every contributor and CI run gets identical dependency versions
- **Unified tool:** `uv venv`, `uv sync`, `uv run`, `uv add` — one tool for all package operations
- **Compatible:** Can fall back to `pip install -e .` if needed — it's a standard Python package

### Negative

- Contributors must install uv (not bundled with Python)
- uv is evolving rapidly — minor CLI changes between versions are possible
- Less Stack Overflow coverage than pip/poetry for troubleshooting

### Notes

- `uv run <command>` executes in the project's venv without requiring activation
- `uv.lock` is NOT gitignored — this is intentional for reproducibility
- Dev dependencies use `[project.optional-dependencies.dev]` to avoid installing dev tools in production

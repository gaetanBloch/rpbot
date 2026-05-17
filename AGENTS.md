# Repository Guidelines

## Project Structure & Module Organization
- `backend/src/rpbot/`: FastAPI application source; domain routers live in `backend/src/rpbot/api/`, prompt pipeline in `backend/src/rpbot/prompt/`.
- `backend/tests/`: pytest suite and shared fixtures (`conftest.py`).
- `clients/web/vanilla/`: static web UI (pure HTML/CSS/JS, no build step).
- `docs/`, `docs/adr/`, `revisions/`: product docs, architecture decisions, and change logs.
- `assets/`: workflow and supporting assets used by integrations.

## Build, Test, and Development Commands
- `uv run uvicorn rpbot.app:app --reload --host 127.0.0.1 --port 8888`: start dev server.
- `uv run pytest` or `uv run pytest backend/tests/test_health.py`: run all tests or a single file.
- `uv run pytest --cov`: run tests with coverage reporting.
- `uv run ruff check backend/` and `uv run ruff format backend/`: lint and format backend code.
- `bun install` and `lefthook install`: set up commitlint and git hooks.

## Coding Style & Naming Conventions
Use Python 3.12, 4-space indentation, 100-char lines, and double quotes. Ruff is the only linter/formatter. Prefer `snake_case` for modules/functions/variables, `PascalCase` for classes, and `test_<what>_<expected>` for tests. Environment variables use the `RPBOT_` prefix.

## Testing Guidelines
Tests are written with pytest + pytest-asyncio (`asyncio_mode = "auto"`). Name files `test_*.py` and functions `test_*`. Coverage is reported for `backend/src/rpbot`, with no minimum threshold yet.

## Commit & Pull Request Guidelines
Git history shows Conventional Commits (e.g., `feat(api): ...`, `docs: ...`) with optional scopes and a 100-char header limit. Follow the same pattern for new commits. PRs should include a clear description, link relevant issues, list tests run, and update affected docs (`README.md`, `CLAUDE.md`, `rules.md`, `docs/adr/`, `revisions/`) when code or behavior changes.

## Configuration Tips
Local configuration is via `.env` (gitignored) using `RPBOT_` variables. See `README.md` for the full list and defaults.

## Agent-Specific Instructions
If you are an automated agent, read `CLAUDE.md` and `rules.md` first and follow their documentation update checklist.

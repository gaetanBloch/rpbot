# RPBot — Project Rules and Conventions

This document defines all coding standards, naming conventions, workflow rules, and project policies for RPBot. All contributors (human and AI) should follow these rules.

---

## Code Style

### Tooling

- **Ruff** is the sole linter and formatter. Do not use black, flake8, isort, or pylint.
- Run `uv run ruff check backend/` to lint and `uv run ruff format backend/` to format.

### Rules

| Setting | Value | Rationale |
|---------|-------|-----------|
| Line length | 100 | Balance between readability and modern screens |
| Quote style | Double (`"`) | Consistent with JSON, most Python projects |
| Indent style | Spaces (4) | PEP 8 standard |
| Target version | Python 3.12 | Use modern syntax (`dict[str, str]`, `type` statement) |

### Enabled Ruff Rule Sets

| Code | Name | What it catches |
|------|------|----------------|
| E, W | pycodestyle | PEP 8 errors and warnings |
| F | Pyflakes | Unused imports, undefined names |
| I | isort | Import ordering (stdlib → third-party → first-party) |
| N | pep8-naming | Naming convention violations |
| UP | pyupgrade | Code upgradable to newer Python syntax |
| B | flake8-bugbear | Common bugs and design problems |
| SIM | flake8-simplify | Unnecessarily complex code |
| TCH | flake8-type-checking | Imports that belong in `TYPE_CHECKING` blocks |
| RUF | Ruff-specific | Ruff's own additional rules |

### Type Hints

- Use modern Python 3.12 syntax: `dict[str, str]`, `list[int]`, `str | None`
- Do **not** use `typing.Dict`, `typing.List`, `typing.Optional` — these are deprecated
- All public functions and methods should have type annotations
- Pydantic models provide validation — use them for API request/response schemas

---

## Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| Files and modules | `snake_case` | `health.py`, `session_manager.py` |
| Classes | `PascalCase` | `Settings`, `ChatRequest` |
| Functions and methods | `snake_case` | `create_app`, `get_session` |
| Variables | `snake_case` | `user_message`, `response_text` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT`, `MAX_RETRIES` |
| Environment variables | `RPBOT_` prefix | `RPBOT_DEBUG`, `RPBOT_HOST` |
| Test files | `test_<module>.py` | `test_health.py`, `test_chat.py` |
| Test functions | `test_<what>_<expected>` | `test_health_returns_ok` |

---

## Git Workflow

### Commit Messages

All commits must follow the [Conventional Commits](https://www.conventionalcommits.org/) specification. This is enforced by commitlint via Lefthook's commit-msg hook.

**Format:**

```
<type>(<optional scope>): <description>

[optional body]

[optional footer(s)]
```

**Allowed types:**

| Type | When to use |
|------|-------------|
| `feat` | New feature or capability |
| `fix` | Bug fix |
| `docs` | Documentation changes only |
| `style` | Code style changes (formatting, no logic change) |
| `refactor` | Code restructuring (no feature or fix) |
| `perf` | Performance improvement |
| `test` | Adding or updating tests |
| `build` | Build system or dependency changes |
| `ci` | CI/CD configuration changes |
| `chore` | Maintenance tasks (cleanup, tooling) |
| `revert` | Reverting a previous commit |

**Rules:**
- Header max length: 100 characters
- Description should be imperative mood: "add feature" not "added feature"
- Use scope to indicate the affected area: `feat(chat): add streaming support`

### Git Hooks (Lefthook)

| Hook | When | What |
|------|------|------|
| pre-commit | Before commit | Ruff lint + format check on staged `.py` files (parallel) |
| commit-msg | After writing message | commitlint validates Conventional Commits format |
| pre-push | Before push | Full pytest suite |

Skip hooks with `--no-verify` only for WIP commits (not recommended for shared branches).

### Branch Strategy

- `main` is the primary branch
- Feature branches: `feat/<description>` (e.g., `feat/chat-endpoint`)
- Bug fix branches: `fix/<description>` (e.g., `fix/session-timeout`)

### Lock File

`uv.lock` is tracked in git. This ensures every developer and CI run uses identical dependency versions. Always run `uv sync` after pulling changes that modify `pyproject.toml` or `uv.lock`.

---

## Testing

### Framework

- **pytest** with **pytest-asyncio** (async mode: auto)
- **pytest-cov** for coverage reporting

### Directory Structure

```
backend/tests/
├── __init__.py          # Makes tests a package (required for imports)
├── conftest.py          # Shared fixtures (app, client)
├── test_health.py       # Tests for health endpoint
└── test_<domain>.py     # One test file per domain module
```

### Conventions

| Rule | Detail |
|------|--------|
| Test discovery | Files named `test_*.py`, functions named `test_*` |
| Fixtures | Defined in `conftest.py` at the appropriate directory level |
| Async tests | Detected automatically (`asyncio_mode = "auto"`) — no decorator needed |
| App isolation | Always use `create_app()` fixture, never import the module-level `app` |
| Assertions | Use plain `assert` — pytest rewrites them for detailed failure output |
| Coverage source | `backend/src/rpbot` only (not test code or dependencies) |

### Running Tests

```bash
uv run pytest                    # All tests
uv run pytest -v                 # Verbose output
uv run pytest --cov              # With coverage report
uv run pytest -k "health"       # Filter by keyword
uv run pytest backend/tests/test_health.py::test_health_returns_ok  # Specific test
```

---

## Dependencies

### Package Manager

**uv** is the sole package manager. Do not use pip, poetry, or conda directly.

| Operation | Command |
|-----------|---------|
| Add runtime dep | `uv add <package>` |
| Add dev dep | `uv add --optional dev <package>` |
| Remove dep | `uv remove <package>` |
| Sync all deps | `uv sync --all-extras` |
| Run in venv | `uv run <command>` |

### Version Pinning

- `pyproject.toml` declares **minimum versions** (e.g., `fastapi>=0.115.0`)
- `uv.lock` records **exact versions** for reproducibility
- After adding or updating dependencies, verify that tests and lint still pass

---

## Architecture

### Patterns

| Pattern | Implementation | Rationale |
|---------|---------------|-----------|
| App factory | `create_app()` in `app.py` | Test isolation, configuration flexibility |
| Router per domain | `api/<domain>.py` with `router = APIRouter()` | Separation of concerns, prevent circular imports |
| Env-based config | `Settings(BaseSettings)` with `RPBOT_` prefix | 12-factor app, no secrets in code |

### Import Rules

- Routers (`api/*.py`) may import from `config`, `models`, and other non-app modules
- Routers must **never** import from `rpbot.app` (prevents circular imports)
- The app factory (`app.py`) imports routers and registers them

### Adding a New Endpoint

1. Create `backend/src/rpbot/api/<domain>.py`
2. Define `router = APIRouter()` and add route handlers
3. Register the router in `create_app()` in `app.py`
4. Create `backend/tests/test_<domain>.py` with tests
5. Run `uv run ruff check backend/` and `uv run pytest`

---

## Documentation

### MANDATORY: Documentation Must Ship with Code

**Every code change MUST include corresponding documentation updates in the same session.** Code is not considered complete until all affected documentation is updated. This is non-negotiable — no exceptions.

When adding or modifying features, endpoints, configuration, architecture patterns, or project structure, you MUST update ALL of the following that are affected:

1. **`CLAUDE.md`** — project structure tree, current state, architecture patterns
2. **`README.md`** — project structure tree, API reference, configuration table, getting started
3. **`docs/prd.md`** — feature checklists and goal status
4. **`revisions/YYYY-MM-DD.md`** — add a new revision entry describing what changed, files affected, and verification results
5. **`rules.md`** — if any conventions changed
6. **`docs/adr/NNN-*.md`** — if a significant architectural decision was made
7. **Code comments and docstrings** — all new modules, classes, and public functions must have docstrings

**Checklist (apply to every session that changes code):**

- [ ] Project structure trees in `CLAUDE.md` and `README.md` reflect new/renamed/deleted files
- [ ] API reference in `README.md` documents all new/changed endpoints
- [ ] Configuration table in `README.md` includes all new env vars
- [ ] Feature checklists in `docs/prd.md` are updated (mark done items with `[x]`)
- [ ] Open items in `revisions/` are updated (check off completed items)
- [ ] A new revision entry is added to `revisions/YYYY-MM-DD.md` with summary, actions, files changed, and verification results
- [ ] All new source files have module-level docstrings
- [ ] All new classes and public functions have docstrings

### What Goes Where

| Document | Purpose | Update when |
|----------|---------|-------------|
| `README.md` | Open-source getting started | Project setup or usage changes |
| `CLAUDE.md` | AI assistant context | Structure, patterns, or conventions change |
| `rules.md` | Coding standards (this file) | Any convention changes |
| `docs/prd.md` | Product requirements | Feature scope or goals change |
| `docs/adr/NNN-*.md` | Architecture decisions | Significant technical choices made |
| `revisions/YYYY-MM-DD.md` | Change logs | Major changes or decisions in a session |

### ADR Format

Architecture Decision Records use the [MADR](https://adr.github.io/madr/) template:
- **Status:** Proposed → Accepted → Deprecated/Superseded
- **Context:** What problem are we solving?
- **Decision:** What did we choose?
- **Alternatives:** What else was considered?
- **Consequences:** Trade-offs (positive and negative)

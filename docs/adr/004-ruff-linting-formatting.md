# ADR-004: Use Ruff for Linting and Formatting

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

Python projects traditionally use multiple tools for code quality:

- **flake8** for linting
- **black** for formatting
- **isort** for import sorting
- **pylint** for deeper analysis

This creates configuration sprawl, slow CI, and version compatibility headaches between tools.

## Decision

Use **Ruff** as the single tool for both linting and formatting, replacing all of the above.

## Configuration

```toml
# In pyproject.toml
[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E", "W", "F", "I", "N", "UP", "B", "SIM", "TCH", "RUF"]
```

### Selected Rule Sets

| Code | Name | What it catches |
|------|------|----------------|
| E, W | pycodestyle | PEP 8 style errors and warnings |
| F | Pyflakes | Unused imports, undefined names, logic errors |
| I | isort | Import ordering and grouping |
| N | pep8-naming | Naming convention violations |
| UP | pyupgrade | Code that can use newer Python syntax |
| B | flake8-bugbear | Common bugs and design problems |
| SIM | flake8-simplify | Code that can be simplified |
| TCH | flake8-type-checking | Imports that should be behind `TYPE_CHECKING` |
| RUF | Ruff-specific | Ruff's own rules for common issues |

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Ruff** (chosen) | Single tool, 10-100x faster, drop-in replacement | Young project, not 100% feature parity with pylint |
| Black + flake8 + isort | Industry standard, battle-tested | Three tools, three configs, slow in CI |
| Pylint | Deepest analysis | Very slow, high false-positive rate, complex config |
| autopep8 | Simple | Less opinionated than black, no import sorting |

## Consequences

### Positive

- **Single config:** All rules in `pyproject.toml` under `[tool.ruff]`
- **Speed:** Lints the entire project in milliseconds — enables pre-commit hooks without friction
- **Consistency:** Formatting is deterministic (like black) — no debates about style
- **Auto-fix:** `ruff check --fix` can auto-fix most issues (import sorting, unused imports, etc.)

### Negative

- Ruff does not cover every pylint rule (we don't need pylint-level analysis currently)
- Contributors familiar with black/flake8 need to learn `ruff` commands (trivial)

### Notes

- Line length of 100 (not 88) was chosen as a balance between readability and fitting modern wide screens
- Double quotes chosen for consistency (matches JSON, most Python codebases)

# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) for the RPBot project. ADRs document significant technical decisions, their context, and consequences.

## Format

Each ADR follows the [MADR](https://adr.github.io/madr/) (Markdown Any Decision Records) template:

- **Status:** Proposed, Accepted, Deprecated, Superseded
- **Context:** What motivates the decision
- **Decision:** What we chose
- **Consequences:** Trade-offs and implications

## Index

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [001](001-python-3.12-runtime.md) | Use Python 3.12 as runtime | Accepted | 2026-01-31 |
| [002](002-fastapi-framework.md) | Use FastAPI as web framework | Accepted | 2026-01-31 |
| [003](003-uv-package-manager.md) | Use uv as package manager | Accepted | 2026-01-31 |
| [004](004-ruff-linting-formatting.md) | Use Ruff for linting and formatting | Accepted | 2026-01-31 |
| [005](005-lefthook-git-hooks.md) | Use Lefthook for git hooks | Accepted | 2026-01-31 |
| [006](006-conventional-commits.md) | Enforce Conventional Commits via commitlint + Bun | Accepted | 2026-01-31 |
| [007](007-apache-2.0-license.md) | License under Apache 2.0 | Accepted | 2026-01-31 |
| [008](008-app-factory-pattern.md) | Use app factory pattern | Accepted | 2026-01-31 |
| [009](009-monorepo-structure.md) | Flat monorepo with future Nx option | Accepted | 2026-01-31 |

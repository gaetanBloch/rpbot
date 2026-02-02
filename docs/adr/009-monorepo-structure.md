# ADR-009: Flat Monorepo with Future Nx Option

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

RPBot will eventually have multiple components:

- **Backend** (Python/FastAPI) — the core service
- **TUI client** (Python, likely Textual or similar)
- **Web client** (TypeScript/React or similar)
- **Desktop client** (Electron, Tauri, or similar)

These could live in separate repositories or in a monorepo.

## Decision

Use a **flat monorepo** structure with conventional directory layout. No monorepo tooling (Nx, Turborepo, etc.) initially — add it when the complexity warrants it.

```
rpbot/
├── backend/          # Python FastAPI service
│   ├── src/rpbot/    # Source code
│   └── tests/        # Test suite
├── clients/          # Frontend clients (future)
│   ├── tui/
│   ├── web/
│   └── desktop/
├── docs/             # Documentation
├── revisions/        # Decision logs
└── pyproject.toml    # Backend config (root level)
```

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Flat monorepo** (chosen) | Simple, one clone, shared docs, atomic changes across components | All code in one repo, no build orchestration |
| Monorepo + Nx | Task caching, dependency graph, affected detection | Overhead for 1-2 active packages, Nx learning curve |
| Polyrepo | Independent versioning, focused PRs | Cross-component changes require multiple PRs, harder to keep in sync |

## Consequences

### Positive

- **Simplicity:** No monorepo tooling to learn or configure
- **Atomic changes:** A single PR can modify the backend API and update the client that consumes it
- **Shared documentation:** CLAUDE.md, rules.md, ADRs apply to all components
- **Easy onboarding:** Clone once, everything is there

### Negative

- No build caching or task orchestration — CI runs everything on every change
- As the project grows, CI may become slower without affected-file detection
- `pyproject.toml` at root level currently only covers the backend — clients will need their own config

### Migration Path

When we have 3+ active packages with meaningful build times, introduce **Nx** for:

- Task dependency graph (`nx affected --target=test`)
- Build caching (skip unchanged packages)
- Consistent task naming across Python and JS packages

This migration should be low-friction since the directory structure already follows monorepo conventions.

# ADR-006: Enforce Conventional Commits via commitlint + Bun

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

Consistent commit messages enable:

- Automated changelog generation
- Semantic versioning automation
- Readable git history
- Easier code review (commit type signals intent)

## Decision

Enforce the **Conventional Commits** specification using **commitlint** (executed via **Bun** as the JS runtime).

## Allowed Commit Types

| Type | Purpose | Example |
|------|---------|---------|
| `feat` | New feature | `feat: add session management` |
| `fix` | Bug fix | `fix: handle null response from LLM` |
| `docs` | Documentation only | `docs: update API reference` |
| `style` | Code style (no logic change) | `style: fix indentation in config` |
| `refactor` | Code change (no feature/fix) | `refactor: extract prompt builder` |
| `perf` | Performance improvement | `perf: cache LLM responses` |
| `test` | Tests only | `test: add edge cases for health` |
| `build` | Build system / dependencies | `build: update FastAPI to 0.116` |
| `ci` | CI configuration | `ci: add GitHub Actions workflow` |
| `chore` | Maintenance | `chore: clean up unused imports` |
| `revert` | Revert previous commit | `revert: undo session cache change` |

## Why Bun (not Node)?

| Runtime | Install size | Startup time | Purpose in this project |
|---------|-------------|--------------|------------------------|
| **Bun** (chosen) | ~80MB | ~10ms | commitlint only (now), potential future web client |
| Node.js | ~100MB+ | ~30ms | Heavier, no other use case currently |

Bun was chosen because it's already planned for potential future frontend work, and `bunx` (like `npx`) runs commitlint without a global install.

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **commitlint + Bun** (chosen) | Standard tool, rich config, Bun reusable later | Requires JS runtime for a Python project |
| gitlint (Python) | Python-native | Less mature, fewer config options than commitlint |
| Manual review | No tooling overhead | Inconsistent, relies on reviewer discipline |
| Cocogitto (Rust) | No JS dependency | Less known, fewer contributors familiar with it |

## Consequences

### Positive

- Every commit message is validated at commit time — no broken conventions reach the repo
- Future changelog generation can be automated from commit history
- Commit type signals intent (`feat` vs `fix` vs `refactor`)
- Header max-length (100 chars) keeps messages concise

### Negative

- Requires Bun installed (additional prerequisite)
- `package.json` and `node_modules/` exist in a Python project (node_modules is gitignored)
- Contributors must learn Conventional Commits format (well-documented, minimal learning curve)

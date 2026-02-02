# ADR-005: Use Lefthook for Git Hooks

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

Automated code quality checks should run before code reaches the remote repository. Git hooks are the standard mechanism, but managing them requires tooling.

## Decision

Use **Lefthook** to orchestrate git hooks (pre-commit, commit-msg, pre-push).

## Hook Configuration

| Hook | Commands | Behavior |
|------|----------|----------|
| `pre-commit` | `ruff check`, `ruff format --check` | Parallel, only on staged `.py` files |
| `commit-msg` | `commitlint --edit` | Validates conventional commit format |
| `pre-push` | `pytest` | Runs full test suite before push |

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Lefthook** (chosen) | Polyglot, parallel execution, single binary, YAML config | Less known than Husky in JS world |
| pre-commit (Python) | Large hook ecosystem, Python-native | Python runtime dependency, can be slow, installs its own venvs |
| Husky (Node) | Dominant in JS ecosystem | Requires Node runtime, not polyglot-friendly |
| Raw git hooks | No dependencies | Not portable, not version-controlled easily, no parallel execution |

## Consequences

### Positive

- **No runtime dependency:** Lefthook is a single Go binary — no Python or Node required to run hooks
- **Parallel execution:** Pre-commit runs ruff check and ruff format simultaneously
- **Polyglot:** Works for Python (ruff, pytest), JS (commitlint), and future languages
- **Staged files only:** `{staged_files}` variable means hooks only check what's being committed — fast
- **Declarative config:** `lefthook.yml` is version-controlled and self-documenting

### Negative

- Contributors must install lefthook (`brew install lefthook` or download binary)
- Less ecosystem of pre-built hooks compared to the `pre-commit` framework

### Notes

- `lefthook install` must be run once after cloning — this is documented in the Getting Started guide
- Hooks can be skipped with `--no-verify` if needed (e.g., WIP commits), but this bypasses all quality checks

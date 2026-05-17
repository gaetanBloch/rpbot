# ADR-012: Interactive Guide Architecture

**Status:** Accepted
**Date:** 2026-02-03
**Context:** New users need guidance to discover RPBot's features

## Decision

Implement an interactive tutorial system using:

1. **Iframe embedding** — The vanilla app runs inside an iframe, allowing the guide overlay to highlight elements without modifying app code
2. **TypeScript components** — Modal, overlay, and scenario logic in typed modules
3. **BDD feature files** — Shared Gherkin scenarios reusable across client implementations
4. **Playwright E2E** — Real browser testing with the actual backend and LLM

## Alternatives Considered

### Alternative 1: Inline tooltips in vanilla app
**Rejected:** Would require significant changes to the vanilla app's pure JS architecture and couple the tutorial logic to the app code.

### Alternative 2: Separate tutorial page with screenshots
**Rejected:** Static content becomes outdated quickly and doesn't provide the hands-on learning experience users need.

### Alternative 3: Third-party tutorial library (Shepherd.js, Intro.js)
**Rejected:** These libraries are designed for direct DOM access, not iframe scenarios. They also add dependencies to what should be a buildless vanilla app.

## Consequences

### Positive
- Tutorial system is completely decoupled from the vanilla app
- Vanilla app remains buildless and framework-free
- BDD scenarios can be reused for React/Electron clients
- E2E tests verify real user flows, not mocked behavior

### Negative
- Cross-origin iframe restrictions may complicate spotlight positioning
- Separate dev server needed for guide development
- Additional build step for the guide (though not for the vanilla app)

## Implementation Details

### Directory Structure
```
clients/web/vanilla/guide/
├── index.html          # Guide entry with iframe
├── src/
│   ├── main.ts         # Entry point
│   ├── guide-app.ts    # Main orchestrator
│   ├── scenario-modal.ts
│   ├── tutorial-overlay.ts
│   └── scenarios/      # Tutorial step definitions
└── e2e/                # Playwright step definitions
```

### E2E Testing Philosophy
- Tests run against the real backend at localhost:8888
- Real LLM server at localhost:1234 (not mocked)
- Echo mode available as fallback for CI without GPU
- Shared Gherkin features ensure consistency across clients

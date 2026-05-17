# Shared E2E Feature Files

This directory contains Gherkin BDD feature files that define the expected behavior of RPBot's web interface. These features are designed to be **reusable across different client implementations** (vanilla JS, React, Electron, etc.).

## Philosophy

**NO MOCKS OR STUBS** — All E2E tests run against the real RPBot backend with a real LLM server. The tests verify actual end-to-end behavior, not simulated responses.

## Directory Structure

```
e2e/
├── features/
│   ├── getting-started.feature     # First-time user flow
│   ├── session-management.feature  # Session lifecycle
│   ├── advanced-settings.feature   # Settings and customization
│   └── export-import.feature       # Data portability
└── README.md                       # This file
```

## Feature Files

| Feature | Description | Tags |
|---------|-------------|------|
| `getting-started.feature` | Character selection, first message, basic chat flow | `@getting-started`, `@smoke` |
| `session-management.feature` | Session creation, persistence, switching, deletion | `@session-management` |
| `advanced-settings.feature` | Temperature, tokens, models, lore, system prompts | `@settings`, `@lore`, `@system-prompt` |
| `export-import.feature` | JSON/Markdown export, conversation import | `@export`, `@import` |

## Running Tests

### Prerequisites

1. **LLM Server** — A local LLM server must be running on `localhost:1234` (LM Studio, ollama, vLLM, etc.)
2. **RPBot Backend** — The backend starts automatically via Playwright's `webServer` config

### Commands

```bash
# Run all E2E tests (requires LLM server at :1234)
bun run test:e2e

# Run with Playwright UI for debugging
bun run test:e2e:ui

# Run specific feature
bun run test:e2e --grep "@getting-started"

# Run smoke tests only
bun run test:e2e --grep "@smoke"
```

### Echo Mode (Fallback)

If no LLM server is available, you can run tests in echo mode for basic smoke testing:

```bash
RPBOT_ECHO_MODE=true bun run test:e2e
```

Echo mode makes the backend return `[Echo] <user message>` instead of LLM responses. This is useful for CI environments without GPU access, but the primary test target is always the real LLM integration.

## Reusing Features

The step definitions are client-specific, but the feature files are shared. To implement these features for a new client:

1. Create a new step definitions directory: `clients/<platform>/<client>/e2e/steps/`
2. Implement step definitions that match the Gherkin steps
3. Update `playwright.config.ts` to include your step files

### Example Step Definition (Vanilla)

```typescript
import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@playwright/test';

Given('the vanilla app is loaded', async function () {
  await this.page.goto('/ui');
  await expect(this.page.locator('#character-list')).toBeVisible();
});

When('I click on the first character in the list', async function () {
  await this.page.click('#character-list li:first-child');
});
```

## Writing New Features

1. Use declarative language that describes user intent, not implementation
2. Keep scenarios focused on a single behavior
3. Use tags for categorization and selective test runs
4. Background steps should set up common preconditions
5. Avoid coupling to specific UI selectors in feature files

### Good

```gherkin
When I send a message "Hello"
Then I should see a response from the character
```

### Bad (too implementation-specific)

```gherkin
When I type "Hello" into #chat-input and click #btn-send
Then div.message.assistant should contain text
```

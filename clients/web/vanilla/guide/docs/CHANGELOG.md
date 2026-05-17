# Changelog

All notable changes to the RPBot Interactive Guide will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-02-03

### Added
- Initial guide infrastructure with Vite + TypeScript + SCSS
- Scenario selection modal with 4 tutorial options
- Tutorial overlay with spotlight highlighting
- Step-by-step instruction panel
- Skip/finish early functionality
- LocalStorage persistence for tutorial completion
- Shared Gherkin feature files for E2E testing
- Playwright BDD step definitions
- Dark theme matching vanilla app aesthetic

### Tutorial Scenarios
- **Getting Started** — Character selection and first message
- **Session Management** — Conversation persistence and history
- **Advanced Settings** — Temperature, lore, system prompts
- **Export & Import** — JSON/Markdown export, file import

### Technical
- Iframe embedding for app isolation
- TypeScript for type safety
- SCSS variables matching vanilla app CSS custom properties
- E2E tests designed for real LLM integration (no mocks)

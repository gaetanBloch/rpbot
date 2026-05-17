# RPBot Interactive Guide — Product Requirements Document

## Overview

The Interactive Guide is a tutorial overlay system that helps new users learn RPBot's features through hands-on walkthroughs. It embeds the vanilla web UI in an iframe and provides step-by-step guidance with spotlight highlighting.

## Goals

1. **Reduce onboarding friction** — New users should be able to send their first message within 2 minutes
2. **Showcase features** — Guide users through session management, settings, and export/import
3. **Non-intrusive** — Users can skip tutorials and access the app directly
4. **Reusable scenarios** — BDD feature files shared across client implementations (vanilla, React, Electron)

## User Stories

### New User
- As a new user, I want to be guided through sending my first message so I can start roleplaying quickly
- As a new user, I want to understand how sessions work so I can manage my conversations
- As a new user, I want to learn about advanced settings so I can customize my experience

### Returning User
- As a returning user, I want to skip the tutorial and go directly to the app
- As a returning user, I want to optionally revisit specific tutorials

## Features

### Phase 1: Core Tutorial System (Current)
- [x] Scenario selection modal
- [x] Tutorial overlay with spotlight
- [x] Step-by-step instructions
- [x] Skip/finish early options
- [x] localStorage persistence for seen status

### Phase 2: Enhanced Tutorials
- [ ] Progress persistence across sessions
- [ ] Achievement badges
- [ ] Video/GIF demonstrations
- [ ] Contextual help tooltips

### Phase 3: Integrations
- [ ] TTS setup guide (qwen3-tts via Gradio)
- [ ] ComfyUI workflow setup guide
- [ ] Character creation guide
- [ ] Lorebook creation guide

## Technical Requirements

### Infrastructure
- Vite for development and build
- TypeScript for type safety
- SCSS for styling (dark theme matching vanilla app)
- Playwright + BDD for E2E testing

### E2E Testing
- **NO MOCKS OR STUBS** — Real backend + real LLM server
- Echo mode as fallback for CI environments without GPU
- Shared Gherkin features across all client implementations

## Tutorial Scenarios

### 1. Getting Started
**Goal:** Send first message
**Steps:**
1. View available characters
2. Select a character
3. See character greeting
4. Type a message
5. Send message
6. See response

### 2. Session Management
**Goal:** Understand conversation persistence
**Steps:**
1. Notice session ID
2. View sessions list
3. Continue conversation
4. Start new chat
5. See session preserved

### 3. Advanced Settings
**Goal:** Customize generation
**Steps:**
1. Open settings panel
2. Learn about temperature
3. Adjust temperature
4. View lore section
5. View system prompts
6. Close settings

### 4. Export & Import
**Goal:** Data portability
**Steps:**
1. Ensure messages exist
2. Find export buttons
3. Export as JSON
4. Export as Markdown
5. Find import button
6. Learn about single-message export

## Success Metrics

- Tutorial completion rate > 70%
- Time to first message < 2 minutes
- User satisfaction rating > 4/5
- Support ticket reduction for basic usage questions

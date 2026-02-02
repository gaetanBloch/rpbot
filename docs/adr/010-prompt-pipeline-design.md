# ADR-010: No-Framework Prompt Pipeline with SillyTavern Compatibility

**Status:** Accepted
**Date:** 2026-02-01
**Deciders:** Project maintainers

## Context

RPBot needs a system prompt construction pipeline that assembles LLM system prompts from character card data, world info/lorebook entries, and user messages. The pipeline must be compatible with the SillyTavern character card ecosystem (V2 spec, macro syntax like `{{char}}`, `{{user}}`).

Two key decisions needed:

1. **Framework choice:** Use a templating/prompt framework (LangChain, Jinja2) or stdlib-only string composition?
2. **Character card format:** Which spec version(s) to target?

## Decision

### No external framework — stdlib string composition only

The prompt pipeline uses plain Python string operations (`str.replace`, `re.sub`, string concatenation) with no templating engine or prompt framework dependency.

### V2 as default format, V1/V3 supported

SillyTavern V2 is the primary target. V1 cards are upcast to V2 (shared fields only, rest defaults). V3 is a forward-looking placeholder that downcasts to V2.

### SillyTavern macro syntax

The pipeline resolves `{{char}}`, `{{user}}`, `{{original}}`, `{{description}}`, `{{personality}}`, `{{scenario}}`, `{{mesExamples}}`, `{{time}}`, and `{{date}}` macros. Unknown macros are left as-is. Single-pass resolution (no nesting, no STscript).

## Alternatives Considered

| Option | Pros | Cons |
|--------|------|------|
| **Stdlib string composition** (chosen) | Zero deps, full control, simple to test, fast | No caching, no reuse of community templates |
| Jinja2 | Industry standard, powerful features | Overkill for `{{macro}}` replacement, new dep |
| LangChain | Prompt management, chain composition | Heavy dep, abstracts too much for our use case |
| STscript execution | Full SillyTavern compatibility | Massive scope, JS runtime needed, security concerns |

## Consequences

### Positive

- **Zero new dependencies** — pure Python, no supply chain risk
- **Fully testable** — all components are pure functions or simple classes
- **SillyTavern compatible** — existing character cards from Chub.ai, RisuAI work unmodified
- **Clear layering** — MacroEngine, WorldInfoScanner, and PromptAssembler have single responsibilities
- **Pipeline at endpoint level** — LLMClient stays a dumb HTTP proxy; business logic is in the route layer

### Negative

- No caching of resolved prompts (acceptable for local LLM latencies)
- Single-pass macros means no nested resolution (intentional simplification)
- V3 support is a placeholder — will need updates as the spec stabilizes
- `character_card` in `ChatRequest` is temporary — will be replaced by character_id + storage

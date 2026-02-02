# ADR-007: License Under Apache 2.0

**Status:** Accepted
**Date:** 2026-01-31
**Deciders:** Project maintainers

## Context

RPBot will be open-sourced. The license must:

- Allow free use, modification, and distribution
- Provide patent protection for contributors and users
- Be compatible with common ML/AI library licenses

## Decision

License the project under **Apache License 2.0**.

## Alternatives Considered

| Option | Permissive | Patent grant | Copyleft | Compatible with GPL v3 |
|--------|-----------|--------------|----------|----------------------|
| **Apache 2.0** (chosen) | Yes | Yes | No | Yes |
| MIT | Yes | No | No | Yes |
| BSD 3-Clause | Yes | No | No | Yes |
| GPL v3 | No (copyleft) | Yes | Yes | Yes |
| AGPL v3 | No (strong copyleft) | Yes | Yes (network) | Yes |

## Consequences

### Positive

- **Patent protection:** Section 3 grants an explicit patent license — contributors can't later claim patent infringement on contributed code
- **Permissive:** Commercial use, modification, distribution all permitted
- **Attribution only:** Users must include the license and notice — no requirement to open-source derivative works
- **Ecosystem compatibility:** Apache 2.0 is compatible with most Python ML libraries (many are Apache 2.0, MIT, or BSD)

### Negative

- Not copyleft — someone could fork, modify, and close-source the result (accepted trade-off for wider adoption)
- Slightly more complex than MIT (patent clause adds legal text)

### Notes

- The `LICENSE` file should be added to the repo root (pending)
- `pyproject.toml` declares `license = "Apache-2.0"` using the SPDX identifier

---
name: testing-strategy
tags: [testing, quality]
profiles: []
token_tier: standard
---

# Testing Strategy

## Pyramid
- Unit (many): fast, isolated
- Integration (some): DB, HTTP, messaging
- E2E (few): critical journeys

## Rules
- Test behavior and contracts
- Cover edge cases and error paths
- Automate regression in CI

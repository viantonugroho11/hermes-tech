---
name: tdd
tags: [tdd, testing, quality]
---

# TDD

## Cycle: Red → Green → Refactor
1. Write failing test
2. Minimal code to pass
3. Refactor (tests stay green)

## Structure: Arrange → Act → Assert
- One assertion per test where possible
- Meaningful test names
- Independent, repeatable tests
- Mocks for external deps

## Pyramid
- E2E (few), Integration (some), Unit (many)
- Test behavior, not implementation
- Test edge cases + error paths
- No testing private methods

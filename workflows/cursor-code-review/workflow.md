# Cursor Code Review

> **Canonical procedure:** skill `/cursor-code-review` (`skills/cursor-code-review/SKILL.md`)

Hermes orchestrates; Cursor Agent executes the review.

## Delegates

1. `@reviewer` — scope review, build prompt, run `delegate.mjs review`, deliver verdict
2. Optional: Bitbucket/GitHub MCP for PR comments

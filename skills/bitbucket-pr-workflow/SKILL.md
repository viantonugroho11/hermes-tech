---
name: bitbucket-pr-workflow
description: Create and manage pull requests on Bitbucket or GitHub
tags: [git, pr, bitbucket, github]
---

# Pull Request Workflow

## Trigger

Feature branch ready for review; user asks to open/update PR.

## Preconditions

- CI green; tests included; diff scoped
- Branch from `main`: `feature/` or `fix/` prefix

## Steps

1. Push branch
2. Create PR via **MCP** (`bitbucket` / `bitbucket-order-tyche`) or terminal
3. Link ticket/acceptance criteria in description
4. Request `@reviewer`; address feedback
5. Squash merge after APPROVE; delete branch

## Bitbucket

See `/bitbucket-cli` for clone, SSH, and API curl patterns.

## Validation

- No force-push to `main`
- Reviewer gate before merge (platform rule)

## Failure handling

- CI fail: fix before PR
- Large diff: split PRs

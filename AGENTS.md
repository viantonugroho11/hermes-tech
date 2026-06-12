# Hermes Engineering Platform

Multi-agent engineering environment on Hermes Agent.

## Routing

Mention a role or let the planner pick (`configs/planner.yaml`):

| Mention | Profile |
|---------|---------|
| `@architect` | architect |
| `@backend` | backend |
| `@frontend` | frontend |
| `@devops` | devops |
| `@qa` | qa |
| `@researcher` | researcher |
| `@documenter` | documenter |
| `@reviewer` | reviewer |
| `@tech-lead` | tech-lead |

Use `delegate_task` for parallel subagent work.

## Facts vs procedures

| Store | Where | Examples |
|-------|-------|----------|
| **Facts** | Hermes `MEMORY.md` / `USER.md` (~2200 chars) | API base URL, team Bitbucket workspace, preferred language |
| **Procedures** | `skills/` (invoke with `/skill-name`) | code review, cursor delegation, feature delivery, incident response |
| **Long docs** | PGVector via `make memory-index` | ADRs in `memory/decisions/`, optional episodes |

Do not put workflows or coding standards in MEMORY.md. Use skills `repo-conventions`, `repo-standards`, `engineering-orchestration`, `cursor-delegate`.

## Cursor delegation

Code review and coding **execute on Cursor Agent**, not in Hermes profiles:

| Skill | Hermes role | Cursor role |
|-------|-------------|-------------|
| `/cursor-code-review` | Scope, prompt, deliver verdict | Review diffs and code |
| `/cursor-coding` | Plan, prompt, verify tests | Implement features/fixes |

Requires `CURSOR_API_KEY` and `make cursor-delegate-setup`. See `/cursor-delegate`.

**Bitbucket private:** local mode only — clone to `projects/` (`make workspace-clone`), mount `/workspace`, PR via Bitbucket MCP. Cloud mode is GitHub-only.

## Slack (Playwright bridge)

Personal Slack entry point on **host Mac** — not inside Docker:

```bash
make slack-playwright-install
make slack-playwright-run
```

Routes `/codereview`, `/code-task`, `/summary`, profile commands → existing Hermes + Cursor. See skill `/slack-playwright-bridge` and `services/slack-playwright/README.md`.

## Principles

1. Hermes-native capabilities before custom code
2. Isolated HERMES_HOME per profile
3. Reviewer gate required before production-impacting merges
4. Documentation is a deliverable
5. Ground claims in repo files, tool output, or retrieved ADRs

## Skills & memory ops

- Skills: `skills/` — progressive disclosure, load on invoke
- Semantic search: `make memory-search Q="..."` or skill `/semantic-memory`
- Memory cleanup: skill `/memory-maintenance`

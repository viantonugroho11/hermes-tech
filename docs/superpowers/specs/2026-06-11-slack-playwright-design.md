# Slack Playwright Bridge — Design Spec

**Date:** 2026-06-11  
**Status:** Approved — implemented in `services/slack-playwright/`  
**Scope:** Personal Slack entry point → existing Hermes + Cursor Agent stack

---

## 1. Problem

Hermes sudah punya Telegram gateway, profiles, skills, MCP, dan Cursor delegation — tapi Slack belum ter-wire di Docker dan user ingin **akun Slack pribadi** (bukan bot Socket Mode) sebagai entry point via browser automation.

## 2. Constraints

| Constraint | Decision |
|------------|----------|
| No new AI agents | Reuse `hermes chat`, `delegate.mjs`, existing profiles |
| Personal security | Hanya owner atau mention `@novi` |
| Playwright = own account | **Host-side** service (bukan di container Hermes) |
| Hermes in Docker | Bridge via `docker exec` ke container profil |
| Code review / code task | **Must** call `delegate.mjs` + existing skills |
| Production quality | Typed Python, DI, idempotency, structured logs |

## 3. Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│  Host Mac — services/slack-playwright/                      │
│                                                             │
│  SlackWatcher (Playwright)                                  │
│       ↓                                                     │
│  SlackCommandRouter (auth + parse)                          │
│       ↓                                                     │
│  HermesBridge ──docker exec──► hermes-{profile} container   │
│       │                         hermes -p {profile} chat -q │
│       │                         + skills preload            │
│       ├─ /codereview ─────────► cursor-bitbucket-review.sh  │
│       │                         or delegate.mjs review      │
│       ├─ /code-task ──────────► delegate.mjs code           │
│       ├─ /summary ────────────► hermes chat (summarize)     │
│       └─ /backend|devops|… ───► profile switch + chat       │
│       ↓                                                     │
│  SlackPoster (Playwright) → reply in thread                 │
└─────────────────────────────────────────────────────────────┘
         ▲                              │
         │  Slack Web (persisted        │  /workspace, MCP,
         │  browser context)            │  memory (existing)
         └──────────────────────────────┘
```

**Why host-side Playwright?**

- Slack Web session = login user pribadi; cookie/state harus persist di Mac user.
- Container Hermes tidak punya display/session Slack user.
- Poster harus mengetik sebagai user sendiri (bukan `hermes send` bot token).

## 4. Module Layout

```text
services/slack-playwright/
├── pyproject.toml
├── README.md
├── .env.example
└── slack_playwright/
    ├── __init__.py
    ├── main.py                 # CLI entry: python -m slack_playwright.main
    ├── config.py               # pydantic-settings
    ├── models.py               # SlackMessage, CommandContext, ExecutionResult
    ├── logging.py              # [SlackWatcher] structured JSON/text
    ├── cache.py                # SQLite processed-message store
    ├── security.py             # Owner + mention validation
    ├── router.py               # SlackCommandRouter
    ├── watcher.py              # SlackWatcher
    ├── poster.py               # SlackPoster
    ├── hermes_bridge.py        # docker exec → hermes chat
    ├── cursor_bridge.py        # docker exec → delegate.mjs / review script
    └── service.py              # Orchestrator loop + DI wiring
```

**Repo integration (no duplication of agent logic):**

| File | Change |
|------|--------|
| `Makefile` | `slack-playwright-install`, `slack-playwright-run` |
| `docker/.env.example` | `SLACK_PLAYWRIGHT_*` vars |
| `skills/slack-playwright-bridge/SKILL.md` | Procedure for Hermes agents |
| `AGENTS.md` | Note Slack Playwright bridge |
| `.gitignore` | `services/slack-playwright/.slack-state/` |

## 5. Security Model

```python
ALLOWED_COMMANDS = {
    "/codereview", "/code-task", "/summary",
    "/backend", "/devops", "/architect", "/documenter", "/help",
}
```

**Process message iff:**

1. `sender_user_id == SLACK_OWNER_USER_ID` (any command), **or**
2. `SLACK_MENTION_HANDLE` (e.g. `novi`) appears in message text **and** command starts with `/`

**Reject:**

- Other users without mention
- Unknown commands (silent ignore)
- Messages from `SlackPoster` (tracked `own_message_ids` + optional `[hermes]` prefix internal only)

**Env:**

```bash
SLACK_OWNER_USER_ID=U0XXXXXXX      # from Slack profile → copy member ID
SLACK_MENTION_HANDLE=novi          # without @
SLACK_WORKSPACE_URL=https://app.slack.com/client/T.../...
SLACK_BROWSER_STATE_PATH=./.slack-state/browser.json
HERMES_DOCKER_CONTAINER_BACKEND=hermes-backend
HERMES_DOCKER_CONTAINER_DEVOPS=hermes-devops
# ...
WORKSPACE_PATH=/workspace          # inside container
DEFAULT_REPO=go-corp-channeling-repayment
```

## 6. Command Flows

### `/codereview PR-123` or Bitbucket URL

1. Router validates auth
2. `CursorBridge.run_review(pr_ref, profile="backend")`
   - Parse PR → `bitbucket-pr-info.mjs` (existing)
   - `cursor-bitbucket-review.sh` or `delegate.mjs review --cwd /workspace/{repo}`
3. Format `result` JSON → Slack thread (chunk if >4000 chars)

### `/code-task buat endpoint cancel order`

1. `CursorBridge.run_code(prompt, cwd=/workspace/{DEFAULT_REPO})`
2. `delegate.mjs code --prompt "..." --cwd ...`
3. Post summary to thread

### `/summary`

1. Watcher collects thread messages (Playwright DOM scrape)
2. `HermesBridge.summarize(messages, profile=current or backend)`
3. `docker exec hermes-backend hermes -p backend chat -q "Summarize..." -Q --accept-hooks`

### `/backend`, `/devops`, `/architect`, `/documenter`

- Set session profile in `CommandContext`
- Forward remaining text to `HermesBridge.chat(profile, prompt)`
- Preload profile skills: `-s cursor-delegate,cursor-coding` etc.

### `/help`

- Static help text via Poster (no Hermes call)

## 7. HermesBridge API

```python
class HermesBridge:
    def chat(self, profile: str, prompt: str, skills: list[str] | None = None) -> str: ...
    def container_for(self, profile: str) -> str: ...
```

Implementation:

```bash
docker exec -i {container} hermes -p {profile} chat \
  -q "{prompt}" -Q --accept-hooks --max-turns 40 \
  [-s skill1,skill2]
```

Timeout: configurable (default 600s for long tasks).

## 8. CursorBridge API

```python
class CursorBridge:
    def run_review(self, pr_ref: str, repo_cwd: str) -> ExecutionResult: ...
    def run_code(self, prompt: str, repo_cwd: str) -> ExecutionResult: ...
```

Implementation:

```bash
docker exec -i hermes-backend sh /opt/hermes/cursor-bitbucket-review.sh "{url}"
# or
docker exec -i hermes-backend node /opt/cursor-delegate/delegate.mjs review \
  --prompt "..." --cwd /workspace/{repo}
```

Parse JSON stdout → `ExecutionResult.result`.

## 9. SlackWatcher

- Launch Chromium persistent context (`SLACK_BROWSER_STATE_PATH`)
- Navigate to `SLACK_WORKSPACE_URL` or channel list
- Poll DOM for new `[data-qa="message"]` (selectors versioned in config)
- Extract: `message_id`, `sender`, `text`, `thread_ts`, `channel`, `timestamp`
- Dedupe via `ProcessedMessageCache` (SQLite: `message_id PRIMARY KEY`)
- Exponential backoff reconnect on navigation failure
- Ignore messages older than service start (optional watermark)

## 10. SlackPoster

- Open thread by `thread_ts` / reply button
- Type multiline with `keyboard.type` + delay jitter (natural typing)
- Split long text into chunks (Slack ~4000 char limit)
- Retry 3× with backoff
- Register posted message IDs to prevent echo loop

## 11. Reliability

| Risk | Mitigation |
|------|------------|
| Duplicate execution | SQLite idempotency key = `{channel}:{ts}` |
| Own-reply loop | Track `own_message_ids`; ignore self sender |
| Race on same thread | Per-thread asyncio Lock |
| Slack DOM change | Selectors in config; health check logs |
| Long Cursor run | Timeout + progress "⏳ Working..." poster update |
| docker exec fail | Retry 2×; log `[Hermes]` status |

## 12. Logging

```text
2026-06-11T12:00:00 [SlackWatcher] channel=C123 ts=1234.5678 sender=U0 owner=true
2026-06-11T12:00:01 [CommandRouter] command=/codereview args=PR-1393 allowed=true
2026-06-11T12:00:02 [CursorAgent] profile=backend pr=1393 status=started
2026-06-11T12:05:00 [CursorAgent] duration_ms=298000 status=finished
2026-06-11T12:05:02 [SlackPoster] thread=1234.5678 chunks=3 status=ok
```

## 13. Approaches Considered

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| **A. Playwright host bridge (chosen)** | Own account, no Slack app approval | DOM fragile, Mac must run | ✅ Recommended |
| B. Hermes native Slack Socket Mode | Stable API | Bot identity, not personal | ❌ Conflicts with goal |
| C. Playwright inside Docker | Isolated | No user session, no display | ❌ Not viable |

## 14. Implementation Phases

1. **Phase 1:** Core package — config, security, router, cache, logging
2. **Phase 2:** HermesBridge + CursorBridge (docker exec)
3. **Phase 3:** SlackWatcher + SlackPoster (Playwright)
4. **Phase 4:** Service loop + Makefile + skill doc
5. **Phase 5:** Manual E2E test with real Slack session

## 15. Open Questions

1. Confirm `SLACK_OWNER_USER_ID` and mention handle (`novi`?)
2. Default Bitbucket repo for `/code-task` when no repo specified?
3. Slack URL: single channel monitor or all DMs + mentions?

---

**Approval required before implementation.**

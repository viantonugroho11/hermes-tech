# Slack Playwright Bridge

Personal Slack entry point for the Hermes Engineering Platform.

Uses **Playwright** on your Mac to monitor Slack Web and reply as your account. Commands are routed to existing **Hermes profiles** and **Cursor Agent** inside Docker — no new AI agents.

## Prerequisites

- Docker: `hermes-backend` (and other profiles) running — `make run`
- Python 3.11+
- Slack Web login (first run opens browser if `SLACK_HEADLESS=false`)

## Setup

```bash
cd services/slack-playwright
cp .env.example .env
# Edit .env — set SLACK_OWNER_USER_ID + channel URL(s)

make slack-playwright-install   # from repo root
make slack-playwright-run       # start bridge
```

Or manually:

```bash
cd services/slack-playwright
pip install -e .
playwright install chromium
python -m slack_playwright.main
```

## Commands

| Command | Action |
|---------|--------|
| `/codereview PR-123` | Cursor review via `cursor-bitbucket-review.sh` |
| `/code-task <prompt>` | Cursor coding via `delegate.mjs` |
| `/summary` | Hermes summarizes thread |
| `/backend`, `/devops`, `/architect`, `/documenter` | Switch profile + chat |
| `/help` | Help text |

## Multiple channels

Monitor 2+ channels in **one bridge process** (one browser, one tab per channel):

```bash
# .env — comma, pipe, or newline separated
SLACK_CHANNEL_URLS=https://app.slack.com/client/TXXX/CAAA,https://app.slack.com/client/TXXX/CBBB
```

Or keep a single channel:

```bash
SLACK_CHANNEL_URL=https://app.slack.com/client/TXXX/CAAA
```

**Alternative:** run separate bridge instances with different `.env` files if you want isolation:

```bash
cp .env .env-team-a
# edit SLACK_CHANNEL_URL + SLACK_BROWSER_STATE_DIR=.slack-state-team-a
. .venv/bin/activate && python -m slack_playwright.main --env .env-team-a
```

## Security

Only processed if:

1. **You** send the command (`SLACK_OWNER_USER_ID`), or
2. Someone **@mentions** you (`SLACK_MENTION_HANDLE=novi`) with a command

Examples:

- ✅ `@novi /codereview PR-1393`
- ✅ `/summary` (from your account)
- ❌ `@john /codereview` (no mention of you)
- ❌ `/codereview` from another user without `@novi`

## Architecture

See `docs/superpowers/specs/2026-06-11-slack-playwright-design.md`.

## Logs

```text
[SlackWatcher] [CommandRouter] [Hermes] [CursorAgent] [SlackPoster]
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Not logged in | Run with `SLACK_HEADLESS=false`, log in once |
| docker exec fails | `make run` — ensure containers are up |
| PR parse error | Use full Bitbucket URL or `PR-123` with `DEFAULT_REPO` set |
| Duplicate replies | Delete `.slack-state/processed.db` |

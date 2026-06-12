from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from slack_playwright.cache import ProcessedMessageCache
from slack_playwright.config import Settings
from slack_playwright.cursor_bridge import CursorBridge
from slack_playwright.hermes_bridge import HermesBridge
from slack_playwright.logging import ComponentLogger
from slack_playwright.models import CommandContext, ExecutionResult, ServiceState
from slack_playwright.poster import SlackPoster
from slack_playwright.router import SlackCommandRouter, PROFILE_COMMANDS
from slack_playwright.watcher import SlackWatcher

HELP_TEXT = """*Hermes Slack Commands*

`/codereview PR-123` — Cursor code review (Bitbucket)
`/code-task <prompt>` — Cursor coding task on default repo
`/summary` — Summarize this thread
`/backend <prompt>` — Hermes backend profile
`/devops <prompt>` — Hermes devops profile
`/architect <prompt>` — Hermes architect profile
`/documenter <prompt>` — Hermes documenter profile
`/help` — Show this message

Security: only you or `@mention` can invoke commands."""


class SlackBridgeService:
    """Orchestrate watcher → router → Hermes/Cursor → poster."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._state = ServiceState()
        self._cache = ProcessedMessageCache(settings.cache_db_path)
        self._router = SlackCommandRouter(
            owner_user_id=settings.slack_owner_user_id,
            mention_handle=settings.slack_mention_handle,
            logger=ComponentLogger("CommandRouter"),
        )
        self._hermes = HermesBridge(settings, logger=ComponentLogger("Hermes"))
        self._cursor = CursorBridge(settings, logger=ComponentLogger("CursorAgent"))
        self._watcher = SlackWatcher(settings, logger=ComponentLogger("SlackWatcher"))
        self._thread_locks: dict[str, asyncio.Lock] = {}
        self._executor = ThreadPoolExecutor(max_workers=2)
        self._log = ComponentLogger("Hermes")

    def _lock_for(self, message: SlackMessage) -> asyncio.Lock:
        key = f"{message.channel_id}:{message.thread_ts}"
        if key not in self._thread_locks:
            self._thread_locks[key] = asyncio.Lock()
        return self._thread_locks[key]

    async def run(self) -> None:
        await self._watcher.start()
        poster = SlackPoster(
            self._watcher.pages,
            self._settings,
            logger=ComponentLogger("SlackPoster"),
        )

        self._log.info("service running", channels=len(self._watcher.pages))
        async for message in self._watcher.watch():
            if self._cache.contains(message.message_id):
                continue
            if message.message_id in self._state.own_message_ids:
                self._cache.mark(message.message_id, is_own=True)
                continue

            ctx = self._router.route(message, active_profile=self._state.active_profile)
            if ctx is None:
                continue

            self._cache.mark(message.message_id)

            async with self._lock_for(message):
                try:
                    if ctx.command != "/help":
                        await poster.post_working(message, label=ctx.command)
                    result = await self._dispatch(ctx)
                    body = self._format_result(ctx, result)
                    posted = await poster.post_thread(message, body)
                    for pid in posted:
                        self._state.own_message_ids.add(pid)
                        self._cache.mark(pid, is_own=True)
                except Exception as exc:  # noqa: BLE001
                    self._log.error("dispatch error", error=str(exc), command=ctx.command)
                    await poster.post_thread(message, f"❌ Error: {exc}")

    async def _dispatch(self, ctx: CommandContext) -> ExecutionResult:
        loop = asyncio.get_running_loop()
        cmd = ctx.command

        if cmd == "/help":
            return ExecutionResult(status="finished", result=HELP_TEXT, duration_ms=0)

        if cmd in PROFILE_COMMANDS:
            self._state.active_profile = PROFILE_COMMANDS[cmd]
            if not ctx.args:
                return ExecutionResult(
                    status="finished",
                    result=f"Switched to *{self._state.active_profile}* profile. Send a prompt.",
                    duration_ms=0,
                )
            return await loop.run_in_executor(
                self._executor,
                lambda: self._hermes.chat(self._state.active_profile, ctx.args),
            )

        if cmd == "/codereview":
            if not ctx.args:
                return ExecutionResult(
                    status="failed",
                    result="",
                    duration_ms=0,
                    error="Usage: /codereview PR-123 or Bitbucket PR URL",
                )
            return await loop.run_in_executor(
                self._executor,
                lambda: self._cursor.run_review(ctx.args),
            )

        if cmd == "/code-task":
            if not ctx.args:
                return ExecutionResult(
                    status="failed",
                    result="",
                    duration_ms=0,
                    error="Usage: /code-task <description>",
                )
            return await loop.run_in_executor(
                self._executor,
                lambda: self._cursor.run_code(ctx.args),
            )

        if cmd == "/summary":
            messages = await self._watcher.collect_thread_messages(ctx.message)
            if not messages:
                messages = [ctx.message.text]
            return await loop.run_in_executor(
                self._executor,
                lambda: self._hermes.summarize_thread(self._state.active_profile, messages),
            )

        return ExecutionResult(
            status="skipped",
            result="",
            duration_ms=0,
            error=f"Unknown command {cmd}",
        )

    @staticmethod
    def _format_result(ctx: CommandContext, result: ExecutionResult) -> str:
        if result.status == "failed":
            err = result.error or "unknown error"
            return f"❌ *{ctx.command}* failed ({result.duration_ms}ms)\n{err}\n\n{result.result}".strip()
        if result.status == "skipped":
            return f"⚠️ Command ignored: {result.error}"
        header = f"✅ *{ctx.command}* ({result.duration_ms}ms)"
        body = result.result or "(no output)"
        return f"{header}\n\n{body}"

from __future__ import annotations

import asyncio
import random

from playwright.async_api import Page

from slack_playwright.config import Settings
from slack_playwright.logging import ComponentLogger
from slack_playwright.models import SlackMessage


class SlackPoster:
    """Post replies to Slack threads via Playwright (typed as the logged-in user)."""

    COMPOSER_SELECTORS = [
        "[data-qa='message_input']",
        "div[role='textbox'][data-qa='message_input']",
        "[data-qa='slack_textarea'] div[role='textbox']",
    ]

    REPLY_SELECTORS = [
        "[data-qa='reply']",
        "button[aria-label='Reply in thread']",
        "[data-qa='message_reply_button']",
    ]

    def __init__(
        self,
        pages: dict[str, Page],
        settings: Settings,
        *,
        logger: ComponentLogger | None = None,
    ) -> None:
        self._pages = pages
        self._settings = settings
        self._log = logger or ComponentLogger("SlackPoster")

    def _page_for(self, message: SlackMessage) -> Page:
        page = self._pages.get(message.channel_id)
        if not page:
            raise RuntimeError(f"No browser tab for channel {message.channel_id}")
        return page

    async def post_thread(self, message: SlackMessage, text: str) -> list[str]:
        """Reply in thread; return synthetic message ids for echo suppression."""
        page = self._page_for(message)
        chunks = self._chunk(text)
        posted_ids: list[str] = []
        for idx, chunk in enumerate(chunks):
            await self._open_thread_reply(page, message.thread_ts)
            await self._type_and_send(page, chunk)
            posted_ids.append(f"{message.channel_id}:{message.thread_ts}:reply:{idx}")
            self._log.info(
                "posted",
                channel=message.channel_id,
                thread=message.thread_ts,
                chunk=f"{idx + 1}/{len(chunks)}",
                status="ok",
            )
            if idx < len(chunks) - 1:
                await asyncio.sleep(1.0 + random.random())
        return posted_ids

    async def post_working(self, message: SlackMessage, label: str = "Working") -> None:
        await self.post_thread(message, f"⏳ {label}…")

    def _chunk(self, text: str) -> list[str]:
        size = self._settings.slack_chunk_size
        if len(text) <= size:
            return [text]
        parts: list[str] = []
        start = 0
        while start < len(text):
            parts.append(text[start : start + size])
            start += size
        return parts

    async def _open_thread_reply(self, page: Page, thread_ts: str) -> None:
        msg = page.locator(f"[data-ts='{thread_ts}']").first
        if await msg.count() == 0:
            return
        await msg.hover()
        for sel in self.REPLY_SELECTORS:
            btn = msg.locator(sel).first
            if await btn.count() > 0:
                await btn.click()
                await asyncio.sleep(0.5)
                return

    async def _type_and_send(self, page: Page, text: str) -> None:
        composer = None
        for sel in self.COMPOSER_SELECTORS:
            loc = page.locator(sel).last
            if await loc.count() > 0:
                composer = loc
                break
        if not composer:
            raise RuntimeError("Slack message composer not found")

        await composer.click()
        await asyncio.sleep(0.2)
        await composer.fill("")
        if len(text) <= 200:
            await composer.type(text, delay=15 + int(random.random() * 20))
        else:
            await composer.fill(text)
        await asyncio.sleep(0.3)
        await composer.press("Enter")

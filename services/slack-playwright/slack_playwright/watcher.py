from __future__ import annotations

import asyncio
import re
from typing import AsyncIterator

from playwright.async_api import BrowserContext, Page, Playwright, async_playwright

from slack_playwright.config import Settings
from slack_playwright.logging import ComponentLogger
from slack_playwright.models import SlackMessage

TS_RE = re.compile(r"^\d+\.\d+$")


class SlackWatcher:
    """Monitor one or more Slack Web channels via Playwright (one tab per channel)."""

    MESSAGE_SELECTORS = [
        "[data-qa='message_container']",
        "[data-qa='virtual-list-item'] [data-qa='message_container']",
        "div.c-message_kit__message",
    ]

    def __init__(
        self,
        settings: Settings,
        *,
        logger: ComponentLogger | None = None,
    ) -> None:
        self._settings = settings
        self._log = logger or ComponentLogger("SlackWatcher")
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None
        self._pages: dict[str, Page] = {}
        self._seen: set[str] = set()

    @property
    def pages(self) -> dict[str, Page]:
        return dict(self._pages)

    def page_for(self, channel_id: str) -> Page | None:
        return self._pages.get(channel_id)

    async def start(self) -> None:
        self._settings.slack_browser_state_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = await async_playwright().start()
        self._context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(self._settings.browser_state_path),
            headless=self._settings.slack_headless,
            viewport={"width": 1400, "height": 900},
        )

        urls = self._settings.channel_urls
        for idx, url in enumerate(urls):
            channel_id = Settings.channel_id_from_url(url)
            if idx == 0 and self._context.pages:
                page = self._context.pages[0]
            else:
                page = await self._context.new_page()
            await page.goto(url, wait_until="domcontentloaded")
            self._pages[channel_id] = page
            self._log.info("channel ready", channel=channel_id, url=url)

        self._log.info("started", channels=len(self._pages))
        await asyncio.sleep(3)

    async def stop(self) -> None:
        if self._context:
            await self._context.close()
        if self._playwright:
            await self._playwright.stop()
        self._log.info("stopped")

    async def watch(self) -> AsyncIterator[SlackMessage]:
        if not self._pages:
            raise RuntimeError("SlackWatcher not started")

        while True:
            for channel_id, page in self._pages.items():
                try:
                    messages = await self._scan_messages(page, channel_id)
                    for msg in messages:
                        if msg.message_id in self._seen:
                            continue
                        self._seen.add(msg.message_id)
                        self._log.info(
                            "new message",
                            sender=msg.sender_user_id,
                            channel=msg.channel_id,
                            thread=msg.thread_ts,
                            ts=msg.timestamp,
                        )
                        yield msg
                except Exception as exc:  # noqa: BLE001
                    self._log.warning(
                        "scan error, reconnecting",
                        channel=channel_id,
                        error=str(exc),
                    )
                    await self._reconnect_channel(channel_id, page)
            await asyncio.sleep(self._settings.slack_poll_interval_sec)

    async def _reconnect_channel(self, channel_id: str, page: Page) -> None:
        url = self._url_for_channel(channel_id)
        if not url:
            return
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(5)
            self._log.info("reconnected", channel=channel_id)
        except Exception as exc:  # noqa: BLE001
            self._log.error("reconnect failed", channel=channel_id, error=str(exc))
            await asyncio.sleep(10)

    def _url_for_channel(self, channel_id: str) -> str | None:
        for url in self._settings.channel_urls:
            if Settings.channel_id_from_url(url) == channel_id:
                return url
        return None

    async def _scan_messages(self, page: Page, channel_id: str) -> list[SlackMessage]:
        found: list[SlackMessage] = []
        for selector in self.MESSAGE_SELECTORS:
            loc = page.locator(selector)
            count = await loc.count()
            if count == 0:
                continue
            for i in range(max(0, count - 25), count):
                el = loc.nth(i)
                msg = await self._parse_message(el, channel_id)
                if msg:
                    found.append(msg)
            if found:
                break
        return found

    async def _parse_message(self, el, channel_id: str) -> SlackMessage | None:  # noqa: ANN001
        ts = await el.get_attribute("data-ts")
        if not ts or not TS_RE.match(ts):
            parent_ts = await el.evaluate(
                """node => {
                    let p = node;
                    while (p) {
                        if (p.dataset && p.dataset.ts) return p.dataset.ts;
                        p = p.parentElement;
                    }
                    return null;
                }"""
            )
            ts = parent_ts
        if not ts:
            return None

        text = await el.evaluate(
            """node => {
                const t = node.querySelector("[data-qa='message-text']");
                return t ? t.innerText : node.innerText;
            }"""
        )
        text = (text or "").strip()
        if not text or "/" not in text:
            return None

        sender_id = await el.evaluate(
            """node => {
                const link = node.querySelector("a[href*='/team/U']");
                if (link) {
                    const m = link.href.match(/\\/team\\/(U[A-Z0-9]+)/);
                    if (m) return m[1];
                }
                const btn = node.querySelector("[data-member-id]");
                if (btn) return btn.getAttribute("data-member-id");
                return "unknown";
            }"""
        )
        sender_name = await el.evaluate(
            """node => {
                const s = node.querySelector("[data-qa='message_sender_name']");
                return s ? s.innerText : "";
            }"""
        )

        message_id = f"{channel_id}:{ts}"
        return SlackMessage(
            message_id=message_id,
            channel_id=channel_id,
            thread_ts=ts,
            timestamp=ts,
            sender_user_id=sender_id or "unknown",
            sender_display_name=(sender_name or "").strip(),
            text=text,
            is_thread_reply=False,
        )

    async def collect_thread_messages(self, message: SlackMessage) -> list[str]:
        page = self._pages.get(message.channel_id)
        if not page:
            return [message.text]
        thread_ts = message.thread_ts
        texts: list[str] = []
        for selector in self.MESSAGE_SELECTORS:
            loc = page.locator(selector)
            count = await loc.count()
            for i in range(count):
                el = loc.nth(i)
                ts = await el.get_attribute("data-ts")
                if not ts:
                    continue
                if ts != thread_ts and not await self._is_in_thread(el, thread_ts):
                    continue
                text = await el.evaluate(
                    """node => {
                        const t = node.querySelector("[data-qa='message-text']");
                        return t ? t.innerText : "";
                    }"""
                )
                if text:
                    texts.append(text.strip())
            if texts:
                break
        return texts

    async def _is_in_thread(self, el, thread_ts: str) -> bool:  # noqa: ANN001
        return await el.evaluate(
            """(node, threadTs) => {
                let p = node;
                while (p) {
                    if (p.dataset && p.dataset.ts === threadTs) return true;
                    p = p.parentElement;
                }
                return false;
            }""",
            thread_ts,
        )

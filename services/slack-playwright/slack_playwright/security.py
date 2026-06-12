from __future__ import annotations

import re

from slack_playwright.models import SlackMessage

ALLOWED_COMMANDS: frozenset[str] = frozenset(
    {
        "/codereview",
        "/code-task",
        "/summary",
        "/backend",
        "/devops",
        "/architect",
        "/documenter",
        "/help",
    }
)

COMMAND_PATTERN = re.compile(
    r"(?:^|\s)(/(?:codereview|code-task|summary|backend|devops|architect|documenter|help))\b(?:\s+(.*))?$",
    re.IGNORECASE | re.DOTALL,
)


def normalize_command(raw: str) -> str:
    cmd = raw.lower().strip()
    if cmd == "/codereview":
        return "/codereview"
    return cmd


def extract_command(text: str) -> tuple[str | None, str]:
    """Return (command, args) or (None, '') if no supported command."""
    text = text.strip()
    match = COMMAND_PATTERN.search(text)
    if not match:
        return None, ""
    command = normalize_command(match.group(1))
    args = (match.group(2) or "").strip()
    if command not in ALLOWED_COMMANDS:
        return None, ""
    return command, args


def is_authorized(
    message: SlackMessage,
    *,
    owner_user_id: str,
    mention_handle: str,
) -> bool:
    """Owner can run any command; others must mention the owner."""
    if message.sender_user_id == owner_user_id:
        return True
    mention = f"@{mention_handle}".lower()
    return mention in message.text.lower()


def strip_mention(text: str, mention_handle: str) -> str:
    return re.sub(rf"@?{re.escape(mention_handle)}\b", "", text, flags=re.IGNORECASE).strip()

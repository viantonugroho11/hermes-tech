from __future__ import annotations

from slack_playwright.logging import ComponentLogger
from slack_playwright.models import CommandContext, SlackMessage
from slack_playwright.security import (
    ALLOWED_COMMANDS,
    extract_command,
    is_authorized,
    strip_mention,
)


PROFILE_COMMANDS: dict[str, str] = {
    "/backend": "backend",
    "/devops": "devops",
    "/architect": "architect",
    "/documenter": "documenter",
}


class SlackCommandRouter:
    """Parse commands, validate sender, dispatch metadata."""

    def __init__(
        self,
        *,
        owner_user_id: str,
        mention_handle: str,
        logger: ComponentLogger | None = None,
    ) -> None:
        self._owner_user_id = owner_user_id
        self._mention_handle = mention_handle
        self._log = logger or ComponentLogger("CommandRouter")

    def route(
        self,
        message: SlackMessage,
        *,
        active_profile: str = "backend",
    ) -> CommandContext | None:
        if not is_authorized(
            message,
            owner_user_id=self._owner_user_id,
            mention_handle=self._mention_handle,
        ):
            self._log.debug(
                "ignored unauthorized",
                sender=message.sender_user_id,
                channel=message.channel_id,
            )
            return None

        cleaned = strip_mention(message.text, self._mention_handle)
        command, args = extract_command(cleaned)
        if command is None:
            return None

        profile = PROFILE_COMMANDS.get(command, active_profile)
        if command in PROFILE_COMMANDS:
            # Profile switch: remaining text after command becomes prompt for next turn
            pass
        elif command in {"/codereview", "/code-task", "/summary"}:
            profile = active_profile

        ctx = CommandContext(
            command=command,
            args=args,
            profile=profile if command not in PROFILE_COMMANDS else profile,
            message=message,
        )

        self._log.info(
            "routed",
            command=command,
            sender=message.sender_user_id,
            channel=message.channel_id,
            thread=message.thread_ts,
            profile=ctx.profile,
        )
        return ctx

    @staticmethod
    def allowed_commands() -> frozenset[str]:
        return ALLOWED_COMMANDS

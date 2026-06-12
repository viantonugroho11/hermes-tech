from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ExecutionStatus = Literal["started", "finished", "failed", "skipped"]


@dataclass(frozen=True)
class SlackMessage:
    """Normalized Slack message from the web client."""

    message_id: str
    channel_id: str
    thread_ts: str
    timestamp: str
    sender_user_id: str
    sender_display_name: str
    text: str
    is_thread_reply: bool = False


@dataclass(frozen=True)
class CommandContext:
    """Parsed, authorized command ready for dispatch."""

    command: str
    args: str
    profile: str | None
    message: SlackMessage


@dataclass
class ExecutionResult:
    status: ExecutionStatus
    result: str
    duration_ms: int
    error: str | None = None
    component: str = "Hermes"


@dataclass
class ServiceState:
    """Runtime session state (active profile, own messages)."""

    active_profile: str = "backend"
    own_message_ids: set[str] = field(default_factory=set)

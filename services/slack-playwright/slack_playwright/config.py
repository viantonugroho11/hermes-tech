from __future__ import annotations

import re
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    slack_owner_user_id: str = Field(..., description="Slack member ID of the owner")
    slack_mention_handle: str = Field(default="novi", description="Handle without @")
    slack_channel_url: str | None = Field(
        default=None,
        description="Single Slack Web channel URL (legacy)",
    )
    slack_channel_urls: str | None = Field(
        default=None,
        description="Multiple channel URLs — comma or newline separated",
    )
    slack_browser_state_dir: Path = Field(default=Path(".slack-state"))
    slack_poll_interval_sec: float = Field(default=2.0, ge=0.5)
    slack_headless: bool = Field(default=False)

    hermes_container_backend: str = "hermes-backend"
    hermes_container_devops: str = "hermes-devops"
    hermes_container_architect: str = "hermes-architect"
    hermes_container_documenter: str = "hermes-documenter"

    bitbucket_workspace: str = "Amartha"
    default_repo: str = "go-corp-channeling-repayment"
    workspace_path: str = "/workspace"

    hermes_chat_timeout_sec: int = Field(default=600, ge=30)
    cursor_task_timeout_sec: int = Field(default=1800, ge=60)

    slack_chunk_size: int = Field(default=3500, ge=500)

    @model_validator(mode="after")
    def require_channel_urls(self) -> Settings:
        if not self.channel_urls:
            raise ValueError("Set SLACK_CHANNEL_URL or SLACK_CHANNEL_URLS")
        return self

    @property
    def channel_urls(self) -> list[str]:
        raw = self.slack_channel_urls or self.slack_channel_url or ""
        urls = [u.strip() for u in re.split(r"[,|\n]+", raw) if u.strip()]
        return urls

    @staticmethod
    def channel_id_from_url(url: str) -> str:
        part = url.rstrip("/").split("/")[-1]
        return part if part.startswith("C") else "unknown"

    def container_for_profile(self, profile: str) -> str:
        mapping = {
            "backend": self.hermes_container_backend,
            "devops": self.hermes_container_devops,
            "architect": self.hermes_container_architect,
            "documenter": self.hermes_container_documenter,
        }
        if profile not in mapping:
            raise ValueError(f"Unknown profile container mapping: {profile}")
        return mapping[profile]

    @property
    def browser_state_path(self) -> Path:
        return self.slack_browser_state_dir / "browser"

    @property
    def cache_db_path(self) -> Path:
        return self.slack_browser_state_dir / "processed.db"

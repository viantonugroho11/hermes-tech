from __future__ import annotations

import json
import subprocess
import time
from typing import Callable

from slack_playwright.config import Settings
from slack_playwright.logging import ComponentLogger
from slack_playwright.models import ExecutionResult


class HermesBridge:
    """Invoke existing Hermes profiles via docker exec."""

    PROFILE_SKILLS: dict[str, list[str]] = {
        "backend": ["cursor-delegate", "cursor-coding", "bitbucket-cli"],
        "devops": ["repo-conventions"],
        "architect": ["engineering-orchestration"],
        "documenter": ["repo-conventions"],
    }

    def __init__(
        self,
        settings: Settings,
        *,
        logger: ComponentLogger | None = None,
        runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    ) -> None:
        self._settings = settings
        self._log = logger or ComponentLogger("Hermes")
        self._run = runner or subprocess.run

    def container_for(self, profile: str) -> str:
        return self._settings.container_for_profile(profile)

    def chat(
        self,
        profile: str,
        prompt: str,
        *,
        skills: list[str] | None = None,
        timeout_sec: int | None = None,
    ) -> ExecutionResult:
        container = self.container_for(profile)
        timeout = timeout_sec or self._settings.hermes_chat_timeout_sec
        skill_list = skills or self.PROFILE_SKILLS.get(profile, [])

        cmd = [
            "docker",
            "exec",
            "-i",
            container,
            "hermes",
            "-p",
            profile,
            "chat",
            "-q",
            prompt,
            "-Q",
            "--accept-hooks",
        ]
        if skill_list:
            cmd.extend(["-s", ",".join(skill_list)])

        self._log.info(
            "chat started",
            profile=profile,
            container=container,
            timeout=timeout,
        )
        start = time.monotonic()
        try:
            proc = self._run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
            output = (proc.stdout or "").strip()
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or "unknown error").strip()
                self._log.error("chat failed", profile=profile, status=proc.returncode)
                return ExecutionResult(
                    status="failed",
                    result=output,
                    duration_ms=duration_ms,
                    error=err,
                    component="Hermes",
                )
            self._log.info("chat finished", profile=profile, duration=duration_ms)
            return ExecutionResult(
                status="finished",
                result=output,
                duration_ms=duration_ms,
                component="Hermes",
            )
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.monotonic() - start) * 1000)
            partial = (exc.stdout or b"").decode() if exc.stdout else ""
            self._log.error("chat timeout", profile=profile, duration=duration_ms)
            return ExecutionResult(
                status="failed",
                result=partial,
                duration_ms=duration_ms,
                error=f"timeout after {timeout}s",
                component="Hermes",
            )

    def summarize_thread(self, profile: str, messages: list[str]) -> ExecutionResult:
        joined = "\n---\n".join(messages[-30:])
        prompt = (
            "Summarize this Slack thread briefly and actionably. "
            "Use bullet points. Max 15 lines.\n\n"
            f"{joined}"
        )
        return self.chat(profile, prompt, skills=["repo-conventions"])

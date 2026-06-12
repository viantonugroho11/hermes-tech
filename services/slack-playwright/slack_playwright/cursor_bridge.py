from __future__ import annotations

import json
import re
import subprocess
import time
from typing import Callable

from slack_playwright.config import Settings
from slack_playwright.logging import ComponentLogger
from slack_playwright.models import ExecutionResult


class CursorBridge:
    """Delegate code review and coding to existing Cursor Agent in Docker."""

    PR_NUMBER_RE = re.compile(r"PR[-\s#]?(\d+)", re.IGNORECASE)
    BITBUCKET_URL_RE = re.compile(r"https?://bitbucket\.org/[^\s]+", re.IGNORECASE)

    def __init__(
        self,
        settings: Settings,
        *,
        logger: ComponentLogger | None = None,
        runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    ) -> None:
        self._settings = settings
        self._log = logger or ComponentLogger("CursorAgent")
        self._run = runner or subprocess.run
        self._container = settings.hermes_container_backend

    def _repo_cwd(self, repo: str | None = None) -> str:
        name = repo or self._settings.default_repo
        return f"{self._settings.workspace_path}/{name}"

    def _resolve_pr_url(self, pr_ref: str) -> str | None:
        url_match = self.BITBUCKET_URL_RE.search(pr_ref)
        if url_match:
            return url_match.group(0).rstrip(").,")

        num_match = self.PR_NUMBER_RE.search(pr_ref)
        if num_match:
            ws = self._settings.bitbucket_workspace
            repo = self._settings.default_repo
            return (
                f"https://bitbucket.org/{ws}/{repo}/pull-requests/{num_match.group(1)}"
            )
        return None

    def run_review(self, pr_ref: str) -> ExecutionResult:
        pr_url = self._resolve_pr_url(pr_ref)
        if not pr_url:
            return ExecutionResult(
                status="failed",
                result="",
                duration_ms=0,
                error=f"Could not parse PR reference: {pr_ref!r}",
                component="CursorAgent",
            )

        cmd = [
            "docker",
            "exec",
            "-i",
            self._container,
            "sh",
            "/opt/hermes/cursor-bitbucket-review.sh",
            pr_url,
        ]
        return self._exec(cmd, label=f"review {pr_url}")

    def run_code(self, prompt: str, *, repo: str | None = None) -> ExecutionResult:
        cwd = self._repo_cwd(repo)
        cmd = [
            "docker",
            "exec",
            "-i",
            self._container,
            "node",
            "/opt/cursor-delegate/delegate.mjs",
            "code",
            "--prompt",
            prompt,
            "--cwd",
            cwd,
            "--no-json",
        ]
        return self._exec(cmd, label=f"code {cwd}")

    def _exec(self, cmd: list[str], *, label: str) -> ExecutionResult:
        timeout = self._settings.cursor_task_timeout_sec
        self._log.info("started", task=label, timeout=timeout)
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
            stderr = (proc.stderr or "").strip()

            if proc.returncode != 0:
                self._log.error("failed", task=label, status=proc.returncode, duration=duration_ms)
                return ExecutionResult(
                    status="failed",
                    result=output,
                    duration_ms=duration_ms,
                    error=stderr or f"exit {proc.returncode}",
                    component="CursorAgent",
                )

            parsed = self._try_parse_json(output)
            result_text = parsed.get("result", output) if parsed else output
            self._log.info("finished", task=label, duration=duration_ms, status="finished")
            return ExecutionResult(
                status="finished",
                result=str(result_text).strip(),
                duration_ms=duration_ms,
                component="CursorAgent",
            )
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.monotonic() - start) * 1000)
            partial = (exc.stdout or b"").decode() if exc.stdout else ""
            self._log.error("timeout", task=label, duration=duration_ms)
            return ExecutionResult(
                status="failed",
                result=partial,
                duration_ms=duration_ms,
                error=f"timeout after {timeout}s",
                component="CursorAgent",
            )

    @staticmethod
    def _try_parse_json(text: str) -> dict | None:
        text = text.strip()
        if not text.startswith("{"):
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

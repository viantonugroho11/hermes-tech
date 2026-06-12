from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone


class ComponentLogger:
    """Structured logger with [Component] prefix."""

    def __init__(self, component: str) -> None:
        self.component = component
        self._logger = logging.getLogger(f"slack_playwright.{component}")

    def _line(self, level: int, msg: str, **fields: object) -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        extras = " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
        body = f"{ts} [{self.component}] {msg}"
        if extras:
            body = f"{body} {extras}"
        self._logger.log(level, body)

    def info(self, msg: str, **fields: object) -> None:
        self._line(logging.INFO, msg, **fields)

    def warning(self, msg: str, **fields: object) -> None:
        self._line(logging.WARNING, msg, **fields)

    def error(self, msg: str, **fields: object) -> None:
        self._line(logging.ERROR, msg, **fields)

    def debug(self, msg: str, **fields: object) -> None:
        self._line(logging.DEBUG, msg, **fields)


def setup_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger("slack_playwright")
    if root.handlers:
        return
    root.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    root.addHandler(handler)

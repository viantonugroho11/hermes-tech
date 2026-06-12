from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

from slack_playwright.config import Settings
from slack_playwright.logging import setup_logging
from slack_playwright.service import SlackBridgeService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Slack Web → Hermes Agent bridge")
    parser.add_argument(
        "--env",
        type=Path,
        default=Path(".env"),
        help="Path to .env file (default: ./ .env in cwd)",
    )
    args = parser.parse_args(argv)

    if args.env.exists():
        load_dotenv(args.env)

    setup_logging()
    try:
        settings = Settings()
    except Exception as exc:  # noqa: BLE001
        print(f"Configuration error: {exc}", file=sys.stderr)
        print("Copy .env.example to .env and fill in SLACK_OWNER_USER_ID, SLACK_CHANNEL_URL", file=sys.stderr)
        return 2

    service = SlackBridgeService(settings)

    try:
        asyncio.run(service.run())
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

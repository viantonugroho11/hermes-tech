from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import Lock


class ProcessedMessageCache:
    """SQLite-backed idempotency store for Slack messages."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._lock = Lock()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_messages (
                    message_id TEXT PRIMARY KEY,
                    processed_at TEXT NOT NULL,
                    is_own INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path)

    def contains(self, message_id: str) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM processed_messages WHERE message_id = ?",
                (message_id,),
            ).fetchone()
            return row is not None

    def mark(self, message_id: str, *, is_own: bool = False) -> None:
        from datetime import datetime, timezone

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO processed_messages (message_id, processed_at, is_own)
                VALUES (?, ?, ?)
                """,
                (message_id, datetime.now(timezone.utc).isoformat(), int(is_own)),
            )
            conn.commit()

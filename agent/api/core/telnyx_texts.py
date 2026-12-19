"""SQLite persistence and Live-compatible read tool for inbound Telnyx SMS/MMS messages."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from strands import tool

from agent.api.core import config as app_config

_db_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS inbound_texts (
    telnyx_message_id TEXT PRIMARY KEY,
    direction TEXT NOT NULL,
    from_number TEXT NOT NULL,
    to_number TEXT NOT NULL,
    text TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    received_at TEXT NOT NULL
)
"""


def db_path() -> Path:
    return app_config.SESSION_STORAGE_DIR / "inbound_texts.sqlite3"


def _connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(_SCHEMA)
    return conn


def _extract_from_number(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("phone_number") or "")
    return str(value or "")


def _extract_to_number(value: Any) -> str:
    if isinstance(value, list) and value:
        first = value[0]
        if isinstance(first, dict):
            return str(first.get("phone_number") or "")
        return str(first or "")
    if isinstance(value, dict):
        return str(value.get("phone_number") or "")
    return str(value or "")


def record_inbound_message(payload: dict[str, Any]) -> bool:
    """Persist a Telnyx ``message.received`` webhook idempotently.

    Returns True when a new row was inserted, False when ignored or duplicate.
    """
    if not isinstance(payload, dict):
        return False
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    event_type = str(data.get("event_type") or "")
    if event_type and event_type != "message.received":
        return False

    message = data.get("payload") if isinstance(data.get("payload"), dict) else data
    message_id = str(message.get("id") or data.get("id") or "").strip()
    if not message_id:
        return False

    direction = str(message.get("direction") or "inbound")
    from_number = _extract_from_number(message.get("from"))
    to_number = _extract_to_number(message.get("to"))
    text = str(message.get("text") or "")
    received_at = str(
        message.get("received_at")
        or data.get("occurred_at")
        or datetime.now(UTC).isoformat()
    )
    payload_json = json.dumps(payload, separators=(",", ":"), default=str)

    with _db_lock:
        conn = _connect()
        try:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO inbound_texts
                    (telnyx_message_id, direction, from_number, to_number, text, payload_json, received_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (message_id, direction, from_number, to_number, text, payload_json, received_at),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()


def list_inbound_texts(limit: int = 20, since: str = "") -> list[dict[str, Any]]:
    """Read inbound Telnyx messages newest first, optionally filtered by ISO timestamp ``since``."""
    bounded = max(1, min(int(limit), 100))
    since_clean = since.strip() if isinstance(since, str) else ""
    with _db_lock:
        conn = _connect()
        try:
            if since_clean:
                rows = conn.execute(
                    """
                    SELECT telnyx_message_id, direction, from_number, to_number, text, received_at
                    FROM inbound_texts
                    WHERE received_at >= ?
                    ORDER BY received_at DESC
                    LIMIT ?
                    """,
                    (since_clean, bounded),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT telnyx_message_id, direction, from_number, to_number, text, received_at
                    FROM inbound_texts
                    ORDER BY received_at DESC
                    LIMIT ?
                    """,
                    (bounded,),
                ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()


@tool
async def number_texts(limit: int = 20, since: str = "") -> dict[str, Any]:
    """List recent inbound text messages sent to Ren's Telnyx phone number.

    Args:
        limit: Maximum number of messages to return (1-100, default 20).
        since: Optional ISO-8601 timestamp; only messages received at or after this time are returned.
    """
    messages = await asyncio.to_thread(list_inbound_texts, limit, since)
    return {"messages": messages, "count": len(messages)}

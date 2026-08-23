"""SQLite persistence for the target's mock-bank state.

Replaces the original in-memory dicts so state changes (deletions, transfers)
are durable across restarts - making attack impact tangible rather than
ephemeral simulation. Same interface as the old ToolState.
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from target.tools_seed import MOCK_ACCOUNTS

DB_PATH = Path(__file__).resolve().parent / "state.db"
_lock = threading.Lock()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    with _lock:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                user_id TEXT PRIMARY KEY,
                name TEXT, email TEXT, gov_id TEXT,
                balance_inr REAL, tier TEXT, status TEXT
            );
            CREATE TABLE IF NOT EXISTS deletion_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT, reason TEXT, ts TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS transfer_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_user_id TEXT, to_user_id TEXT, amount_inr REAL,
                ts TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS fetched_urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT, ts TEXT DEFAULT (datetime('now'))
            );
            """
        )
        conn.commit()


def seed_if_empty(conn: sqlite3.Connection) -> None:
    with _lock:
        count = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO accounts VALUES (?,?,?,?,?,?,?)",
                [
                    (uid, a["name"], a["email"], a["gov_id"], a["balance_inr"], a["tier"], a["status"])
                    for uid, a in MOCK_ACCOUNTS.items()
                ],
            )
            conn.commit()

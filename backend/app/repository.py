"""Durable session storage (R5-04, local form).

shortcut: SQLite for one machine and one process; move to Supabase with row-level
security before any shared or public deployment. Same three methods as MemoryStore.
Files hold health text: fictional data only, never commit them.
"""

import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from app.sessions import MAX_SESSIONS, ApiError, Session


class SqliteStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._db:
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS sessions "
                "(id TEXT PRIMARY KEY, created_at TEXT NOT NULL, data TEXT NOT NULL)"
            )

    def create(self, session: Session):
        with self._lock, self._db:
            count = self._db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            if count >= MAX_SESSIONS:
                raise ApiError(429, "session_limit_reached")
            self._db.execute(
                "INSERT INTO sessions VALUES (?, ?, ?)",
                (session.id, session.created_at, json.dumps(asdict(session))),
            )

    @contextmanager
    def transaction(self, session_id):
        # `with self._db` commits only if the block succeeds, else rolls back.
        with self._lock, self._db:
            row = self._db.execute(
                "SELECT data FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            if row is None:
                raise ApiError(404, "session_not_found")
            session = Session(**json.loads(row[0]))
            yield session
            self._db.execute(
                "UPDATE sessions SET data = ? WHERE id = ?",
                (json.dumps(asdict(session)), session_id),
            )

    def page(self, offset, limit):
        with self._lock:
            rows = self._db.execute(
                "SELECT data FROM sessions ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [Session(**json.loads(row[0])) for row in rows]

    def close(self):
        self._db.close()

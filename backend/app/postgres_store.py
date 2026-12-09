"""Supabase PostgreSQL adapter for the session engine's transaction contract."""

import threading
import time
from contextlib import contextmanager
from dataclasses import asdict

import psycopg
from psycopg.pq import TransactionStatus
from psycopg.types.json import Jsonb

from app.sessions import MAX_SESSIONS, ApiError, Session

MAX_IDLE_CONNECTIONS = 4
# Idle connections older than this are closed rather than reused.
IDLE_SECONDS = 60.0


class PostgresStore:
    def __init__(self, dsn: str):
        self._dsn = dsn
        # Small keep-alive pool: one remote TLS handshake + auth per container
        # instead of per transaction (an answer turn runs three transactions).
        self._idle = []
        self._idle_lock = threading.Lock()

    def _connect(self):
        """Input: none | Action: open a new database connection | Output: connection."""
        # Transaction-mode Supabase poolers do not require prepared statements.
        return psycopg.connect(self._dsn, connect_timeout=5, prepare_threshold=None)

    def _checkout(self):
        """Input: none | Action: reuse recent idle or open | Output: (conn, reused)."""
        now = time.monotonic()
        with self._idle_lock:
            while self._idle:
                conn, idle_since = self._idle.pop()
                if now - idle_since < IDLE_SECONDS and not conn.closed:
                    return conn, True
                conn.close()
        return self._connect(), False

    def _checkin(self, conn):
        """Input: used connection | Action: pool if clean, else close | Output: None."""
        if (
            not conn.closed
            and not conn.broken
            and conn.info.transaction_status == TransactionStatus.IDLE
        ):
            with self._idle_lock:
                if len(self._idle) < MAX_IDLE_CONNECTIONS:
                    self._idle.append((conn, time.monotonic()))
                    return
        conn.close()

    def _begin(self, sql, params=None):
        """Input: first statement | Action: run, retry if stale | Output: conn, cursor.

        A pooled connection may have been closed server-side while idle. The first
        statement is the only safe retry point: nothing has run in the transaction.
        """
        conn, reused = self._checkout()
        try:
            return conn, conn.execute(sql, params)
        except psycopg.OperationalError:
            conn.close()
            if not reused:
                raise
        conn = self._connect()
        try:
            return conn, conn.execute(sql, params)
        except BaseException:
            conn.close()
            raise

    @contextmanager
    def _connection(self, sql, params=None):
        """Input: first statement | Action: one transaction | Output: (conn, cursor)."""
        try:
            conn, cursor = self._begin(sql, params)
            try:
                yield conn, cursor
                conn.commit()
            except BaseException:
                try:
                    conn.rollback()
                except psycopg.Error:
                    conn.close()
                raise
            finally:
                self._checkin(conn)
        except psycopg.Error:
            raise ApiError(503, "session_storage_unavailable") from None

    def create(self, session: Session):
        state = asdict(session)
        del state["answers"]  # A newly created interview has no decisions.
        # Serialize admissions only, so concurrent creators respect the cap.
        with self._connection("SELECT pg_advisory_xact_lock(205081, 1)") as (conn, _):
            count = conn.execute("SELECT count(*) FROM hackrift.sessions").fetchone()[0]
            if count >= MAX_SESSIONS:
                raise ApiError(429, "session_limit_reached")
            conn.execute(
                "INSERT INTO hackrift.sessions (id, created_at, state) "
                "VALUES (%s, %s, %s)",
                (session.id, session.created_at, Jsonb(state)),
            )

    @contextmanager
    def transaction(self, session_id):
        with self._connection(
            "SELECT state FROM hackrift.sessions WHERE id = %s FOR UPDATE",
            (session_id,),
        ) as (conn, cursor):
            row = cursor.fetchone()
            if row is None:
                raise ApiError(404, "session_not_found")
            # Read decisions after acquiring the parent lock. This second query
            # sees commits made by a prior lock holder under READ COMMITTED.
            answers = dict(
                conn.execute(
                    "SELECT question_id, record FROM hackrift.answers "
                    "WHERE session_id = %s",
                    (session_id,),
                ).fetchall()
            )
            session = Session(**row[0], answers=answers)
            before = asdict(session)
            old_answers = before.pop("answers")
            yield session
            state = asdict(session)
            answers = state.pop("answers")
            if state != before:
                conn.execute(
                    "UPDATE hackrift.sessions SET state = %s WHERE id = %s",
                    (Jsonb(state), session_id),
                )
            for question_id, record in answers.items():
                if record != old_answers.get(question_id):
                    conn.execute(
                        """INSERT INTO hackrift.answers
                           (session_id, question_id, record) VALUES (%s, %s, %s)
                           ON CONFLICT (session_id, question_id) DO UPDATE
                           SET record = excluded.record""",
                        (session_id, question_id, Jsonb(record)),
                    )

    def page(self, offset, limit):
        with self._connection(
            """SELECT s.state, (
                   SELECT jsonb_object_agg(a.question_id, a.record)
                   FROM hackrift.answers a WHERE a.session_id = s.id
               ) FROM hackrift.sessions s
               ORDER BY s.created_at DESC, s.id LIMIT %s OFFSET %s""",
            (limit, offset),
        ) as (_, cursor):
            rows = cursor.fetchall()
        return [Session(**state, answers=answers or {}) for state, answers in rows]

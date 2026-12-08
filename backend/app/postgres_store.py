"""Supabase PostgreSQL adapter for the session engine's transaction contract."""

from contextlib import contextmanager
from dataclasses import asdict

import psycopg
from psycopg.types.json import Jsonb

from app.sessions import MAX_SESSIONS, ApiError, Session


class PostgresStore:
    def __init__(self, dsn: str):
        self._dsn = dsn

    @contextmanager
    def _connection(self):
        try:
            # Transaction-mode Supabase poolers do not require prepared statements.
            with psycopg.connect(
                self._dsn, connect_timeout=5, prepare_threshold=None
            ) as connection:
                yield connection
        except psycopg.Error:
            raise ApiError(503, "session_storage_unavailable") from None

    def create(self, session: Session):
        state = asdict(session)
        del state["answers"]  # A newly created interview has no decisions.
        with self._connection() as conn:
            # Serialize admissions only, so concurrent creators respect the cap.
            conn.execute("SELECT pg_advisory_xact_lock(205081, 1)")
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
        with self._connection() as conn:
            row = conn.execute(
                "SELECT state FROM hackrift.sessions WHERE id = %s FOR UPDATE",
                (session_id,),
            ).fetchone()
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
        with self._connection() as conn:
            rows = conn.execute(
                """SELECT s.state, (
                       SELECT jsonb_object_agg(a.question_id, a.record)
                       FROM hackrift.answers a WHERE a.session_id = s.id
                   ) FROM hackrift.sessions s
                   ORDER BY s.created_at DESC, s.id LIMIT %s OFFSET %s""",
                (limit, offset),
            ).fetchall()
        return [Session(**state, answers=answers or {}) for state, answers in rows]

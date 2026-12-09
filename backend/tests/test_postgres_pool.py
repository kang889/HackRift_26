"""PostgresStore connection reuse, without a database (fake psycopg connections)."""

import unittest
from dataclasses import asdict
from unittest.mock import Mock, patch

import psycopg
from psycopg.pq import TransactionStatus

from app.postgres_store import PostgresStore
from app.sessions import ApiError, Session


def session_state():
    state = asdict(
        Session(id="s1", token_hash="h", survey_id="survey", survey_version="1")
    )
    del state["answers"]
    return state


def fake_connection(first_error=None):
    """A connection whose first SELECT returns one session row."""
    conn = Mock(closed=False, broken=False)
    conn.info.transaction_status = TransactionStatus.IDLE
    row = Mock()
    row.fetchone.return_value = (session_state(),)
    answers = Mock()
    answers.fetchall.return_value = []

    def execute(sql, params=None):
        if first_error is not None and "FOR UPDATE" in sql:
            raise first_error
        return row if "FOR UPDATE" in sql else answers

    conn.execute.side_effect = execute
    return conn


class PoolTests(unittest.TestCase):
    def store(self, *connections):
        connect = Mock(side_effect=list(connections))
        patcher = patch("app.postgres_store.psycopg.connect", connect)
        patcher.start()
        self.addCleanup(patcher.stop)
        return PostgresStore("postgresql://fictional"), connect

    def test_consecutive_transactions_share_one_connection(self):
        conn = fake_connection()
        store, connect = self.store(conn)
        for _ in range(3):
            with store.transaction("s1") as s:
                self.assertEqual(s.id, "s1")
        connect.assert_called_once()
        self.assertEqual(conn.commit.call_count, 3)
        conn.close.assert_not_called()

    def test_stale_pooled_connection_is_replaced_once(self):
        first, fresh = fake_connection(), fake_connection()
        store, connect = self.store(first, fresh)
        with store.transaction("s1"):
            pass
        first.execute.side_effect = psycopg.OperationalError("server closed")
        with store.transaction("s1") as s:
            self.assertEqual(s.id, "s1")
        self.assertEqual(connect.call_count, 2)
        first.close.assert_called()

    def test_failure_on_a_fresh_connection_is_not_retried(self):
        broken = fake_connection(psycopg.OperationalError("down"))
        store, connect = self.store(broken)
        with self.assertRaises(ApiError) as caught, store.transaction("s1"):
            pass
        self.assertEqual(caught.exception.code, "session_storage_unavailable")
        connect.assert_called_once()

    def test_body_error_rolls_back_and_keeps_the_clean_connection(self):
        conn = fake_connection()
        store, connect = self.store(conn)
        with self.assertRaises(ApiError), store.transaction("s1"):
            raise ApiError(409, "stale_question")
        conn.rollback.assert_called_once()
        conn.commit.assert_not_called()
        with store.transaction("s1"):
            pass
        connect.assert_called_once()

    def test_unclean_connection_is_closed_not_pooled(self):
        conn = fake_connection()
        conn.info.transaction_status = TransactionStatus.INERROR
        store, _ = self.store(conn, fake_connection())
        with store.transaction("s1"):
            pass
        conn.close.assert_called_once()

    def test_expired_idle_connection_is_closed(self):
        old, new = fake_connection(), fake_connection()
        store, connect = self.store(old, new)
        with patch("app.postgres_store.time.monotonic", return_value=0.0):
            with store.transaction("s1"):
                pass
        with patch("app.postgres_store.time.monotonic", return_value=1000.0):
            with store.transaction("s1"):
                pass
        self.assertEqual(connect.call_count, 2)
        old.close.assert_called_once()

"""Store-layer tests for memory functions in gateway.store.profile.

Tests upsert_memory, query_memories, delete_memory, and TTL handling
without a live database -- psycopg is stubbed by conftest.py.
"""
import json
from unittest.mock import patch, MagicMock
from datetime import datetime

from gateway.store.profile import (
    upsert_memory,
    query_memories,
    delete_memory,
)


def _mock_conn_with_returning(returning_value):
    cur = MagicMock()
    cur.fetchone.return_value = returning_value
    cur.fetchall.return_value = []
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestUpsertMemory:
    """Tests for upsert_memory."""

    @patch("gateway.store.profile.get_connection")
    def test_upsert_returns_memory_id(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((55,))

        mem_id = upsert_memory(
            user_id=1,
            kind="kg_preference",
            key="emma_loves_dinosaurs",
            value={"subject": "Emma", "predicate": "loves", "object": "dinosaurs"},
        )

        assert mem_id == 55

    @patch("gateway.store.profile.get_connection")
    def test_upsert_with_custom_ttl(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((56,))

        mem_id = upsert_memory(
            user_id=1,
            kind="kg_history",
            key="tried_thai",
            value={"text": "Family tried Thai food"},
            ttl_days=60,
        )

        assert mem_id == 56
        # Verify the expires_at parameter was passed (not None)
        cur = mock_conn_fn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        call_args = cur.execute.call_args[0][1]
        expires_at = call_args[4]  # 5th positional param
        assert expires_at is not None

    @patch("gateway.store.profile.get_connection")
    def test_upsert_without_key_always_inserts(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((57,))

        mem_id = upsert_memory(
            user_id=1,
            kind="kg_pattern",
            key=None,
            value={"text": "Bedtime drifting later"},
        )

        assert mem_id == 57
        cur = mock_conn_fn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        sql = cur.execute.call_args[0][0]
        # The no-key path should NOT have ON CONFLICT
        assert "ON CONFLICT" not in sql


class TestQueryMemories:
    """Tests for query_memories."""

    @patch("gateway.store.profile.get_connection")
    def test_query_by_kind(self, mock_conn_fn):
        now_str = str(datetime.utcnow())
        cur = MagicMock()
        cur.fetchall.return_value = [
            (1, "kg_preference", "emma_dinos", json.dumps({"subject": "Emma"}), now_str, None),
        ]
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        results = query_memories(user_id=1, kinds=["kg_preference"])

        assert len(results) == 1
        assert results[0]["kind"] == "kg_preference"

    @patch("gateway.store.profile.get_connection")
    def test_query_empty_returns_list(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchall.return_value = []
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        results = query_memories(user_id=1)

        assert results == []


class TestDeleteMemory:
    """Tests for delete_memory."""

    @patch("gateway.store.profile.get_connection")
    def test_delete_returns_true_when_found(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = ("preference", "manual-key", None)
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        assert delete_memory(user_id=1, mem_id=55) is True

    @patch("gateway.store.profile.get_connection")
    def test_delete_returns_false_when_not_found(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = None
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        assert delete_memory(user_id=1, mem_id=999) is False

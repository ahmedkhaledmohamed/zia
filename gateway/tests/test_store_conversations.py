"""Store-layer tests for gateway.store.conversations.

Tests conversation CRUD, message handling, and soft-delete
without a live database -- psycopg is stubbed by conftest.py.
"""
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from gateway.store.conversations import (
    create_conversation,
    add_message,
    list_conversations,
    delete_conversation,
    _generate_title,
)


def _mock_conn_with_returning(returning_value):
    cur = MagicMock()
    cur.fetchone.return_value = returning_value
    cur.fetchall.return_value = []
    cur.rowcount = 1
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestCreateConversation:
    """Tests for create_conversation."""

    @patch("gateway.store.conversations.get_connection")
    def test_create_returns_id(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((7,))

        conv_id = create_conversation(user_id=1, title="Test Chat")

        assert conv_id == 7

    @patch("gateway.store.conversations.get_connection")
    def test_create_without_title(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((8,))

        conv_id = create_conversation(user_id=1)

        assert conv_id == 8


class TestAddMessage:
    """Tests for add_message."""

    @patch("gateway.store.conversations.get_connection")
    def test_add_message_returns_msg_id(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = (101,)
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        msg_id = add_message(
            conversation_id=7,
            user_id=1,
            role="user",
            content="Plan dinner for tonight",
        )

        assert msg_id == 101
        # Verify both INSERT (message) and UPDATE (conversation) were issued
        assert cur.execute.call_count == 2


class TestListConversations:
    """Tests for list_conversations."""

    @patch("gateway.store.conversations.get_connection")
    def test_list_returns_empty_for_no_rows(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning(None)

        result = list_conversations(user_id=1)

        assert result == []

    @patch("gateway.store.conversations.get_connection")
    def test_list_with_status_filter(self, mock_conn_fn):
        now = datetime.now(timezone.utc)
        cur = MagicMock()
        cur.fetchall.return_value = [
            (1, "Chat 1", "active", 5, now, now),
        ]
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = list_conversations(user_id=1, status="active")

        assert len(result) == 1
        assert result[0]["status"] == "active"


class TestDeleteConversation:
    """Tests for delete_conversation (soft delete via SQL DELETE)."""

    @patch("gateway.store.conversations.get_connection")
    def test_delete_returns_true_when_found(self, mock_conn_fn):
        cur = MagicMock()
        cur.rowcount = 1
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        assert delete_conversation(conversation_id=7, user_id=1) is True

    @patch("gateway.store.conversations.get_connection")
    def test_delete_returns_false_when_not_found(self, mock_conn_fn):
        cur = MagicMock()
        cur.rowcount = 0
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        assert delete_conversation(conversation_id=999, user_id=1) is False


class TestGenerateTitle:
    """Tests for _generate_title helper."""

    def test_user_message_generates_title(self):
        title = _generate_title("Plan meals for this week please", "user")
        assert title is not None
        assert len(title) <= 53  # 50 chars + "..."

    def test_assistant_message_returns_none(self):
        assert _generate_title("Here is your meal plan", "assistant") is None

    def test_long_message_truncated(self):
        long_msg = "A" * 100
        title = _generate_title(long_msg, "user")
        assert title.endswith("...")

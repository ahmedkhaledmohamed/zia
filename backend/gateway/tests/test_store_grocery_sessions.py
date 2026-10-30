"""Store-layer tests for gateway.store.grocery_sessions.

Tests session lifecycle (create, check/uncheck, complete, abandon)
without requiring a live database -- psycopg is stubbed by conftest.py.
"""
import json
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from gateway.store.grocery_sessions import (
    create_grocery_session,
    check_item,
    complete_session,
    abandon_session,
    get_session,
)


SAMPLE_ITEMS = [
    {"name": "Milk", "aisle": "Dairy", "quantity": 1, "unit": "gallon"},
    {"name": "Bread", "aisle": "Bakery", "quantity": 2, "unit": "loaves"},
    {"name": "Apples", "aisle": "Produce", "quantity": 6, "unit": ""},
]


def _mock_conn_with_returning(returning_value):
    """Build a mock psycopg connection whose cursor returns *returning_value*."""
    cur = MagicMock()
    cur.fetchone.return_value = returning_value
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestCreateGrocerySession:
    """Tests for create_grocery_session."""

    @patch("gateway.store.grocery_sessions.get_connection")
    def test_create_session_returns_id(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning(None)
        mock_conn_fn.return_value.cursor.return_value.__enter__.return_value.fetchone.side_effect = [None, (42,)]

        session_id = create_grocery_session(user_id=1, items=SAMPLE_ITEMS)

        assert session_id == 42

    @patch("gateway.store.grocery_sessions.get_connection")
    def test_create_session_normalizes_items(self, mock_conn_fn):
        """Items should get checked=False and skipped=False defaults."""
        conn_obj = _mock_conn_with_returning(None)
        conn_obj.cursor.return_value.__enter__.return_value.fetchone.side_effect = [None, (1,)]
        mock_conn_fn.return_value = conn_obj

        create_grocery_session(user_id=1, items=[{"name": "Eggs"}])

        # Inspect the JSON blob passed to INSERT
        cur = conn_obj.cursor.return_value.__enter__.return_value
        call_args = cur.execute.call_args
        items_json = call_args[0][1][2]  # third positional param
        items = json.loads(items_json)
        assert items[0]["checked"] is False
        assert items[0]["skipped"] is False
        assert items[0]["aisle"] == "Other"  # default
        assert items[0]["quantity"] is None  # Missing measurements remain unknown.


class TestCheckItem:
    """Tests for check_item (check and uncheck)."""

    def _session_dict(self, items=None):
        return {
            "id": 10,
            "status": "in_progress",
            "items": items or [
                {"name": "Milk", "checked": False, "checked_at": None, "skipped": False},
                {"name": "Bread", "checked": False, "checked_at": None, "skipped": False},
            ],
            "items_total": 2,
            "auto_add_to_pantry": True,
        }

    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    @patch("gateway.store.grocery_sessions._locked_session")
    def test_check_item_increments_count(self, mock_get, mock_conn_fn, _hh):
        mock_get.return_value = self._session_dict()
        mock_conn_fn.return_value = _mock_conn_with_returning(None)

        result = check_item(session_id=10, user_id=1, item_name="Milk", checked=True)

        assert result["items_checked"] == 1
        assert result["progress_percent"] == 50.0

    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    @patch("gateway.store.grocery_sessions._locked_session")
    def test_uncheck_item(self, mock_get, mock_conn_fn, _hh):
        items = [
            {"name": "Milk", "checked": True, "checked_at": "2025-01-01T00:00:00", "skipped": False},
        ]
        mock_get.return_value = self._session_dict(items)
        mock_get.return_value["items_total"] = 1
        mock_conn_fn.return_value = _mock_conn_with_returning(None)

        result = check_item(session_id=10, user_id=1, item_name="Milk", checked=False)

        assert result["items_checked"] == 0

    @patch("gateway.store.grocery_sessions._locked_session")
    def test_check_nonexistent_item_returns_error(self, mock_get):
        mock_get.return_value = self._session_dict()

        result = check_item(session_id=10, user_id=1, item_name="Nonexistent")

        assert "error" in result


class TestCompleteSession:
    """Tests for complete_session."""

    @patch("gateway.store.grocery_sessions._update_pantry", return_value=["Milk"])
    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    @patch("gateway.store.grocery_sessions._locked_session")
    def test_complete_marks_status(self, mock_get, mock_conn_fn, _hh, _pantry):
        mock_get.return_value = {
            "id": 10,
            "status": "in_progress",
            "items": [
                {"name": "Milk", "checked": True, "checked_at": "2025-01-01", "skipped": False},
                {"name": "Bread", "checked": False, "checked_at": None, "skipped": True},
            ],
            "items_total": 2,
            "auto_add_to_pantry": True,
        }
        mock_conn_fn.return_value = _mock_conn_with_returning(None)

        result = complete_session(session_id=10, user_id=1)

        assert result["status"] == "completed"
        assert result["items_checked"] == 1
        assert result["items_skipped"] == 1

    @patch("gateway.store.grocery_sessions._locked_session")
    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    def test_complete_already_done_returns_confirmation(self, mock_conn, _hh, mock_get):
        mock_get.return_value = {"id": 10, "status": "completed", "items": [], "items_total": 0,
                                 "auto_add_to_pantry": True}
        result = complete_session(session_id=10, user_id=1)
        assert result["status"] == "completed"


class TestAbandonSession:
    """Tests for abandon_session."""

    @patch("gateway.store.grocery_sessions._locked_session", return_value={"status": "in_progress", "items_checked": 3, "items_total": 5})
    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    def test_abandon_returns_status(self, mock_conn_fn, _hh, _session):
        mock_conn_fn.return_value = _mock_conn_with_returning((3, 5))

        result = abandon_session(session_id=10, user_id=1)

        assert result["status"] == "abandoned"
        assert result["items_checked"] == 3
        assert result["items_total"] == 5

    @patch("gateway.store.grocery_sessions.get_household_user_ids", return_value=[1])
    @patch("gateway.store.grocery_sessions.get_connection")
    def test_abandon_missing_session_returns_error(self, mock_conn_fn, _hh):
        mock_conn_fn.return_value = _mock_conn_with_returning(None)
        # fetchone returns None => row is None
        cur = mock_conn_fn.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = None

        result = abandon_session(session_id=999, user_id=1)

        assert "error" in result

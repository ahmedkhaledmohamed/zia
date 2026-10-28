"""Store-layer tests for household_members functions.

Tests get_household_user_ids and get_household_id_for_user without a
live database -- psycopg is stubbed by conftest.py.
"""
from unittest.mock import patch, MagicMock

from gateway.store.household_members import (
    get_household_user_ids,
    get_household_id_for_user,
)


def _mock_conn(fetchone=None, fetchall=None):
    cur = MagicMock()
    cur.fetchone.return_value = fetchone
    cur.fetchall.return_value = fetchall if fetchall is not None else []
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestGetHouseholdUserIds:
    """Tests for get_household_user_ids."""

    @patch("gateway.store.household_members.get_connection")
    def test_returns_all_household_members(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn(fetchall=[(1,), (2,), (3,)])

        result = get_household_user_ids(user_id=1)

        assert result == [1, 2, 3]

    @patch("gateway.store.household_members.get_connection")
    def test_returns_solo_when_no_household(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn(fetchall=[])

        result = get_household_user_ids(user_id=42)

        assert result == [42]


class TestGetHouseholdIdForUser:
    """Tests for get_household_id_for_user."""

    @patch("gateway.store.household_members.get_connection")
    def test_returns_household_id(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn(fetchone=(7,))

        result = get_household_id_for_user(user_id=1)

        assert result == 7

    @patch("gateway.store.household_members.get_connection")
    def test_returns_none_when_not_in_household(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn(fetchone=None)

        result = get_household_id_for_user(user_id=99)

        assert result is None

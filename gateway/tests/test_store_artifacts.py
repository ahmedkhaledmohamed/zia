"""Store-layer tests for gateway.store.artifacts.

Tests CRUD operations with a mocked psycopg connection.
Dependencies are stubbed by conftest.py.
"""
from unittest.mock import patch, MagicMock
from datetime import datetime

from gateway.store.artifacts import (
    create_artifact,
    list_artifacts,
    get_artifact,
    delete_artifact,
)

FAKE_USER = 42


class TestCreateArtifact:
    """Tests for create_artifact."""

    @patch("gateway.store.artifacts.upsert_memory")
    @patch("gateway.store.artifacts.get_connection")
    def test_create_returns_id(self, mock_conn, mock_upsert):
        cur = MagicMock()
        cur.fetchone.return_value = (7,)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        result = create_artifact(FAKE_USER, "meal_plan", "Weekly dinners", {"days": ["Mon"]})

        assert result == 7
        cur.execute.assert_called_once()

    @patch("gateway.store.artifacts.upsert_memory")
    @patch("gateway.store.artifacts.get_connection")
    def test_create_writes_memory_for_meal_plan(self, mock_conn, mock_upsert):
        cur = MagicMock()
        cur.fetchone.return_value = (10,)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        create_artifact(FAKE_USER, "meal_plan", "Dinners", {"days": ["Mon"]})

        mock_upsert.assert_called_once()
        call_kwargs = mock_upsert.call_args
        assert call_kwargs[1]["kind"] == "preference"
        assert call_kwargs[1]["key"] == "meals/plan/10"


class TestListArtifacts:
    """Tests for list_artifacts."""

    @patch("gateway.store.artifacts.get_household_user_ids", return_value=[42])
    @patch("gateway.store.artifacts.get_connection")
    def test_list_with_type_filter(self, mock_conn, mock_household):
        ts = datetime(2025, 1, 1, 0, 0, 0)
        cur = MagicMock()
        cur.fetchall.return_value = [
            (1, 42, "meal_plan", "Dinner plan", {"days": ["Mon"]}, ts),
        ]
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        result = list_artifacts(FAKE_USER, artifact_type="meal_plan")

        assert len(result) == 1
        assert result[0]["artifact_type"] == "meal_plan"
        assert result[0]["created_at"] == "2025-01-01T00:00:00"

    @patch("gateway.store.artifacts.get_household_user_ids", return_value=[42])
    @patch("gateway.store.artifacts.get_connection")
    def test_list_empty(self, mock_conn, mock_household):
        cur = MagicMock()
        cur.fetchall.return_value = []
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        result = list_artifacts(FAKE_USER)

        assert result == []


class TestDeleteArtifact:
    """Tests for delete_artifact."""

    @patch("gateway.store.artifacts.get_connection")
    def test_delete_returns_true(self, mock_conn):
        cur = MagicMock()
        cur.rowcount = 1
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        assert delete_artifact(1, FAKE_USER) is True

    @patch("gateway.store.artifacts.get_connection")
    def test_delete_returns_false_when_not_found(self, mock_conn):
        cur = MagicMock()
        cur.rowcount = 0
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        assert delete_artifact(999, FAKE_USER) is False

"""Route-level tests for /v1/account endpoints.

Uses a minimal FastAPI app with the account router to avoid loading
the full app (which requires JWT keys at import time).
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.account import router
from gateway.auth.dependencies import get_current_user
from gateway.deps import get_db

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True, db=None):
    """Build a lightweight test client with the account router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestDataSummary:
    """Tests for GET /v1/account/data-summary."""

    def test_data_summary_returns_counts(self):
        mock_db = MagicMock()
        mock_db.execute.return_value.scalar.return_value = 5
        client = _make_client(db=mock_db)

        resp = client.get("/v1/account/data-summary")
        assert resp.status_code == 200
        body = resp.json()
        assert body["user_id"] == FAKE_USER_ID
        assert "data_counts" in body

    def test_data_summary_includes_expected_keys(self):
        mock_db = MagicMock()
        mock_db.execute.return_value.scalar.return_value = 0
        client = _make_client(db=mock_db)

        resp = client.get("/v1/account/data-summary")
        body = resp.json()
        counts = body["data_counts"]
        assert "saved_items" in counts
        assert "memories" in counts
        assert "conversations" in counts
        assert "ai_requests" in counts

    def test_data_summary_requires_auth(self):
        mock_db = MagicMock()
        client = _make_client(authed=False, db=mock_db)
        resp = client.get("/v1/account/data-summary")
        assert resp.status_code == 401


class TestDeleteAccount:
    """Tests for DELETE /v1/account/delete."""

    @patch("gateway.routes.account.delete_user_account")
    def test_delete_returns_success(self, mock_delete):
        mock_db = MagicMock()
        mock_delete.return_value = {
            "deleted_counts": {"artifacts": 3, "memories": 10}
        }
        client = _make_client(db=mock_db)

        resp = client.delete("/v1/account/delete")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "details" in body

    def test_delete_requires_auth(self):
        mock_db = MagicMock()
        client = _make_client(authed=False, db=mock_db)
        resp = client.delete("/v1/account/delete")
        assert resp.status_code == 401

    @patch("gateway.routes.account.delete_user_account", side_effect=Exception("db error"))
    def test_delete_handles_errors(self, mock_delete):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.delete("/v1/account/delete")
        assert resp.status_code == 500

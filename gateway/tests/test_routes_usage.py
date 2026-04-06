"""Route-level tests for /v1/usage endpoints.

Uses a minimal FastAPI app with the usage router to avoid loading
the full app (which requires JWT keys at import time).
Dependencies are stubbed via conftest.py.

Note: usage.py defines its own local get_db; we override it on the router.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.usage import router, get_db
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True, db=None):
    """Build a lightweight test client with the usage router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestUsageSummary:
    """Tests for GET /v1/usage/summary."""

    @patch("gateway.routes.usage.get_user_usage_summary")
    def test_summary_returns_data(self, mock_summary):
        mock_db = MagicMock()
        mock_summary.return_value = {
            "total_requests": 10,
            "total_tokens": 5000,
            "total_cost_cents": 25,
            "by_intent": {"meals": 5, "routines": 3, "chores": 2},
            "tier": "free",
        }
        client = _make_client(db=mock_db)

        resp = client.get("/v1/usage/summary")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_requests"] == 10
        assert body["tier"] == "free"

    def test_summary_requires_auth(self):
        mock_db = MagicMock()
        client = _make_client(authed=False, db=mock_db)
        resp = client.get("/v1/usage/summary")
        assert resp.status_code == 401

    @patch("gateway.routes.usage.get_user_usage_summary", side_effect=Exception("db error"))
    def test_summary_handles_errors(self, mock_summary):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.get("/v1/usage/summary")
        assert resp.status_code == 500


class TestFounderStatus:
    """Tests for GET /v1/usage/founder-status (no auth required)."""

    @patch("gateway.routes.usage.get_founder_slots_remaining", return_value=50)
    @patch("gateway.routes.usage.is_founder_available", return_value=True)
    def test_founder_status_returns_availability(self, mock_avail, mock_slots):
        client = _make_client(authed=False)
        resp = client.get("/v1/usage/founder-status")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["slots_remaining"] == 50
        assert "total_slots" in body

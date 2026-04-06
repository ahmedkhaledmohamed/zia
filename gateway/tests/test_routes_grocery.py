"""Route-level tests for /v1/grocery-sessions endpoints.

Uses a minimal FastAPI app with the grocery-sessions router to avoid loading
the full app. Store-layer functions are mocked.
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.grocery_sessions import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42

SAMPLE_SESSION = {
    "id": 1,
    "user_id": FAKE_USER_ID,
    "status": "active",
    "items": [
        {"name": "pasta", "aisle": "Dry Goods", "quantity": 2, "unit": "boxes", "checked": False},
        {"name": "tomatoes", "aisle": "Produce", "quantity": 4, "unit": "", "checked": False},
    ],
    "created_at": "2025-06-01T10:00:00",
}


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestStartSession:
    """Tests for POST /v1/grocery-sessions/start."""

    @patch("gateway.routes.grocery_sessions.get_session", return_value=SAMPLE_SESSION)
    @patch("gateway.routes.grocery_sessions.create_grocery_session", return_value=1)
    @patch("gateway.routes.grocery_sessions.get_active_session", return_value=None)
    def test_start_creates_session(self, mock_active, mock_create, mock_get):
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/start", json={
            "items": [{"name": "pasta", "aisle": "Dry Goods", "quantity": 2, "unit": "boxes"}],
        })
        assert resp.status_code == 200
        assert resp.json()["id"] == 1
        mock_create.assert_called_once()

    @patch("gateway.routes.grocery_sessions.get_active_session", return_value=SAMPLE_SESSION)
    def test_start_blocked_when_active_session_exists(self, mock_active):
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/start", json={
            "items": [{"name": "milk"}],
        })
        assert resp.status_code == 200
        assert resp.json()["error"] == "active_session_exists"


class TestCheckItem:
    """Tests for POST /v1/grocery-sessions/{id}/check."""

    @patch("gateway.routes.grocery_sessions.check_item")
    def test_check_item_success(self, mock_check):
        mock_check.return_value = {"checked": True, "progress": "1/5"}
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/1/check", json={
            "item_name": "pasta",
            "checked": True,
        })
        assert resp.status_code == 200
        assert resp.json()["checked"] is True

    @patch("gateway.routes.grocery_sessions.check_item")
    def test_check_item_error(self, mock_check):
        mock_check.return_value = {"error": "Session not found"}
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/999/check", json={
            "item_name": "pasta",
        })
        assert resp.status_code == 400


class TestSkipItem:
    """Tests for POST /v1/grocery-sessions/{id}/skip."""

    @patch("gateway.routes.grocery_sessions.skip_item")
    def test_skip_item_success(self, mock_skip):
        mock_skip.return_value = {"skipped": True, "item": "pasta"}
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/1/skip", json={
            "item_name": "pasta",
        })
        assert resp.status_code == 200
        assert resp.json()["skipped"] is True


class TestCompleteSession:
    """Tests for POST /v1/grocery-sessions/{id}/complete."""

    @patch("gateway.routes.grocery_sessions.analytics")
    @patch("gateway.routes.grocery_sessions.complete_session")
    def test_complete_session_success(self, mock_complete, mock_analytics):
        mock_complete.return_value = {"status": "completed", "items_checked": 3, "items_total": 5}
        client = _make_client()
        resp = client.post("/v1/grocery-sessions/1/complete", json={"notes": "Got everything"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
        mock_analytics.capture.assert_called_once()


class TestGetActiveSession:
    """Tests for GET /v1/grocery-sessions/active."""

    @patch("gateway.routes.grocery_sessions.get_active_session", return_value=None)
    def test_no_active_session(self, mock_active):
        client = _make_client()
        resp = client.get("/v1/grocery-sessions/active")
        assert resp.status_code == 200
        assert resp.json()["has_active_session"] is False

    @patch("gateway.routes.grocery_sessions.get_active_session", return_value=SAMPLE_SESSION)
    def test_has_active_session(self, mock_active):
        client = _make_client()
        resp = client.get("/v1/grocery-sessions/active")
        assert resp.status_code == 200
        assert resp.json()["has_active_session"] is True
        assert resp.json()["session"]["id"] == 1

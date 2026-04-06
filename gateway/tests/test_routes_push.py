"""Route-level tests for /v1/push endpoints.

Uses a minimal FastAPI app with the push router to avoid loading
the full app. Service-layer functions are mocked.
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.push import router, get_db
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    mock_session = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_session
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestRegisterDeviceToken:
    """Tests for POST /v1/push/register."""

    @patch("gateway.routes.push.register_device_token", new_callable=AsyncMock, return_value=True)
    def test_register_success(self, mock_register):
        client = _make_client()
        resp = client.post("/v1/push/register", json={
            "device_token": "abc123token",
            "platform": "ios",
            "app_version": "2.1.0",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "registered" in body["message"].lower()

    @patch("gateway.routes.push.register_device_token", new_callable=AsyncMock, return_value=False)
    def test_register_failure(self, mock_register):
        client = _make_client()
        resp = client.post("/v1/push/register", json={
            "device_token": "badtoken",
            "platform": "ios",
        })
        assert resp.status_code == 500


class TestGetNotificationPreferences:
    """Tests for GET /v1/push/preferences."""

    @patch("gateway.store.profile.get_or_create_profile")
    def test_get_preferences_defaults(self, mock_profile):
        mock_profile.return_value = {"preferences": {}}
        client = _make_client()
        resp = client.get("/v1/push/preferences")
        assert resp.status_code == 200
        body = resp.json()
        assert body["enabled"] is True
        assert body["quiet_start"] == "21:30"
        assert body["quiet_end"] == "07:00"

    @patch("gateway.store.profile.get_or_create_profile")
    def test_get_preferences_custom(self, mock_profile):
        mock_profile.return_value = {
            "preferences": {
                "notifications": {
                    "enabled": False,
                    "morning_briefing": False,
                    "quiet_start": "22:00",
                    "quiet_end": "08:00",
                }
            }
        }
        client = _make_client()
        resp = client.get("/v1/push/preferences")
        assert resp.status_code == 200
        body = resp.json()
        assert body["enabled"] is False
        assert body["morning_briefing"] is False
        assert body["quiet_start"] == "22:00"


class TestUpdatePreferences:
    """Tests for PATCH /v1/push/preferences."""

    @patch("gateway.store.profile.update_profile")
    @patch("gateway.store.profile.get_or_create_profile")
    def test_update_preferences(self, mock_profile, mock_update):
        mock_profile.return_value = {
            "preferences": {
                "notifications": {
                    "enabled": True,
                    "quiet_start": "21:30",
                    "quiet_end": "07:00",
                }
            }
        }
        client = _make_client()
        resp = client.patch("/v1/push/preferences", json={
            "enabled": False,
            "quiet_start": "23:00",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["enabled"] is False
        assert body["quiet_start"] == "23:00"
        mock_update.assert_called_once()

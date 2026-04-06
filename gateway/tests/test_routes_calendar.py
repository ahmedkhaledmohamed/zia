"""Route-level tests for /v1/calendar endpoints.

Uses a minimal FastAPI app with the calendar router to avoid loading
the full app. Memory store calls are mocked.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.calendar import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestCalendarSync:
    """Tests for POST /v1/calendar/sync."""

    @patch("gateway.routes.calendar.upsert_memory")
    def test_sync_events_stored(self, mock_upsert):
        """Calendar events are stored as kg_schedule memories."""
        client = _make_client()
        payload = {
            "events": [
                {
                    "title": "Soccer Practice",
                    "start": "2025-03-15T16:00:00",
                    "end": "2025-03-15T17:30:00",
                    "recurring": True,
                },
                {
                    "title": "Dentist Appointment",
                    "start": "2025-03-20T10:00:00",
                    "recurring": False,
                },
            ]
        }
        resp = client.post("/v1/calendar/sync", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["synced"] == 2
        assert mock_upsert.call_count == 2

        # Check that recurring events get longer TTL
        first_call_kwargs = mock_upsert.call_args_list[0]
        assert first_call_kwargs.kwargs["ttl_days"] == 90
        # Non-recurring gets shorter TTL
        second_call_kwargs = mock_upsert.call_args_list[1]
        assert second_call_kwargs.kwargs["ttl_days"] == 14

    @patch("gateway.routes.calendar.upsert_memory")
    def test_activity_implication_detected(self, mock_upsert):
        """Activity keywords trigger quick_dinner implication."""
        client = _make_client()
        payload = {
            "events": [
                {
                    "title": "Soccer Practice",
                    "start": "2025-03-15T16:00:00",
                }
            ]
        }
        resp = client.post("/v1/calendar/sync", json=payload)
        assert resp.status_code == 200

        stored_value = mock_upsert.call_args.kwargs["value"]
        assert stored_value["implication"] == "quick_dinner"

    def test_sync_requires_auth(self):
        """Calendar sync endpoint requires authentication."""
        client = _make_client(authed=False)
        payload = {"events": [{"title": "Test", "start": "2025-03-15T10:00:00"}]}
        resp = client.post("/v1/calendar/sync", json=payload)
        assert resp.status_code == 401

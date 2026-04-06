"""Route-level tests for /v1/feedback endpoints.

Uses a minimal FastAPI app with the feedback router to avoid loading
the full app. Store and service calls are mocked.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.feedback import router, get_db
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True, db=None):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestSubmitFeedback:
    """Tests for POST /v1/feedback/submit."""

    @patch("gateway.routes.feedback.process_feedback")
    @patch("gateway.routes.feedback.analytics")
    @patch("gateway.routes.feedback.store_submit_feedback", return_value=1)
    def test_submit_thumbs_up(self, mock_store, mock_analytics, mock_process):
        client = _make_client(db=MagicMock())
        resp = client.post(
            "/v1/feedback/submit",
            json={
                "feedback_type": "thumbs_up",
                "target_type": "artifact",
                "target_id": 10,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["feedback_id"] == 1
        assert "adjust" in body["message"].lower() or "got it" in body["message"].lower()

    def test_submit_requires_auth(self):
        client = _make_client(authed=False, db=MagicMock())
        resp = client.post(
            "/v1/feedback/submit",
            json={
                "feedback_type": "thumbs_up",
                "target_type": "artifact",
            },
        )
        assert resp.status_code == 401


class TestFeedbackStats:
    """Tests for GET /v1/feedback/stats."""

    @patch("gateway.routes.feedback.get_user_feedback_stats")
    def test_stats_returns_data(self, mock_stats):
        mock_stats.return_value = {
            "total_feedback": 5,
            "thumbs_up": 3,
            "thumbs_down": 2,
            "by_intent": {"meals": 3},
            "common_issues": ["too_long"],
            "common_strengths": ["helpful"],
        }

        client = _make_client(db=MagicMock())
        resp = client.get("/v1/feedback/stats")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_feedback"] == 5
        assert body["thumbs_up"] == 3

    def test_stats_requires_auth(self):
        client = _make_client(authed=False, db=MagicMock())
        resp = client.get("/v1/feedback/stats")
        assert resp.status_code == 401

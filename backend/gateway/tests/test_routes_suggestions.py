"""Route-level tests for /v1/suggestions endpoints.

Uses a minimal FastAPI app with the suggestions router to avoid loading
the full app (which requires JWT keys at import time).
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.suggestions import router
from gateway.auth.dependencies import get_current_user
from gateway.deps import get_db

FAKE_USER_ID = 42

SAMPLE_SUGGESTION = {
    "id": "sug_bedtime_1",
    "type": "bedtime_routine",
    "title": "Time for a bedtime routine",
    "description": "It's evening -- set up a calming routine for the kids.",
    "icon": "moon",
    "color": "#5E5CE6",
    "action_label": "Plan routine",
    "deep_link": "zia://routines",
    "priority": 1,
    "context": {"time_of_day": "evening"},
    "context_reason": "It's after 7pm",
    "relevance_score": 0.85,
    "card_variant": "action",
}


def _make_client(*, authed: bool = True, db=None):
    """Build a lightweight test client with the suggestions router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestGetSuggestions:
    """Tests for GET /v1/suggestions."""

    @patch("gateway.routes.suggestions.analytics")
    @patch("gateway.routes.suggestions.generate_suggestions")
    def test_returns_suggestions_list(self, mock_gen, mock_analytics):
        mock_db = MagicMock()
        mock_gen.return_value = [SAMPLE_SUGGESTION]
        client = _make_client(db=mock_db)

        resp = client.get("/v1/suggestions")
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 1
        assert body["suggestions"][0]["id"] == "sug_bedtime_1"

    @patch("gateway.routes.suggestions.analytics")
    @patch("gateway.routes.suggestions.generate_suggestions", return_value=[])
    def test_returns_empty_list(self, mock_gen, mock_analytics):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)

        resp = client.get("/v1/suggestions")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    def test_requires_auth(self):
        mock_db = MagicMock()
        client = _make_client(authed=False, db=mock_db)
        resp = client.get("/v1/suggestions")
        assert resp.status_code == 401


class TestDismissSuggestion:
    """Tests for POST /v1/suggestions/dismiss."""

    @patch("gateway.routes.suggestions.analytics")
    @patch("gateway.routes.suggestions.dismiss_suggestion", return_value=True)
    def test_dismiss_succeeds(self, mock_dismiss, mock_analytics):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)

        resp = client.post(
            "/v1/suggestions/dismiss",
            json={"suggestion_id": "sug_bedtime_1"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "dismissed"

    @patch("gateway.routes.suggestions.dismiss_suggestion", return_value=False)
    def test_dismiss_failure_returns_500(self, mock_dismiss):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)

        resp = client.post(
            "/v1/suggestions/dismiss",
            json={"suggestion_id": "sug_bedtime_1"},
        )
        assert resp.status_code == 500

    def test_dismiss_requires_auth(self):
        mock_db = MagicMock()
        client = _make_client(authed=False, db=mock_db)
        resp = client.post(
            "/v1/suggestions/dismiss",
            json={"suggestion_id": "sug_bedtime_1"},
        )
        assert resp.status_code == 401

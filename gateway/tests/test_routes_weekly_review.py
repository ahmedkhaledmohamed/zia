"""Route-level tests for /v1/review endpoints.

Uses a minimal FastAPI app with the weekly review router to avoid loading
the full app. Agent and context builder calls are mocked.
"""
from unittest.mock import MagicMock, patch, AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.weekly_review import router, get_db
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42

FAKE_STATS = {
    "routines_completed": 5,
    "routines_total": 7,
    "avg_bedtime": "20:30",
    "streak_days": 3,
    "meals_planned": 4,
    "meals_this_week": ["pasta", "tacos"],
    "grocery_trips": 1,
    "chores_completed": 3,
    "chores_total": 5,
}


def _make_client(*, authed: bool = True, db=None):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestWeeklyReview:
    """Tests for GET /v1/review/weekly."""

    @patch("gateway.routes.weekly_review.WeeklyReviewAgent")
    @patch("gateway.routes.weekly_review.build_context")
    def test_get_weekly_review(self, mock_ctx, mock_agent_cls):
        mock_ctx.return_value = {"profile": {"household": {}}}
        agent_instance = MagicMock()
        agent_instance.run = AsyncMock(return_value={
            "text": "Great week!",
            "meta": {
                "stats": FAKE_STATS,
                "week_start": "2026-03-30",
                "week_end": "2026-04-05",
            },
        })
        mock_agent_cls.return_value = agent_instance

        client = _make_client(db=MagicMock())
        resp = client.get("/v1/review/weekly")
        assert resp.status_code == 200
        body = resp.json()
        assert body["text"] == "Great week!"
        assert body["stats"]["routines_completed"] == 5

    @patch("gateway.routes.weekly_review.WeeklyReviewAgent")
    @patch("gateway.routes.weekly_review.build_context")
    def test_weekly_review_empty_week(self, mock_ctx, mock_agent_cls):
        mock_ctx.return_value = {"profile": {}}
        empty_stats = {k: 0 if isinstance(v, int) else ([] if isinstance(v, list) else None)
                       for k, v in FAKE_STATS.items()}
        empty_stats["meals_this_week"] = []
        agent_instance = MagicMock()
        agent_instance.run = AsyncMock(return_value={
            "text": "Quiet week.",
            "meta": {"stats": empty_stats, "week_start": "", "week_end": ""},
        })
        mock_agent_cls.return_value = agent_instance

        client = _make_client(db=MagicMock())
        resp = client.get("/v1/review/weekly")
        assert resp.status_code == 200
        assert resp.json()["stats"]["routines_completed"] == 0

    def test_weekly_review_requires_auth(self):
        client = _make_client(authed=False, db=MagicMock())
        resp = client.get("/v1/review/weekly")
        assert resp.status_code == 401

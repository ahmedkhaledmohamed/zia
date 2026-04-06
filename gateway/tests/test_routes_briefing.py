"""Route-level tests for /v1/briefing endpoints.

Uses a minimal FastAPI app with the briefing router to avoid loading
the full app. Agent and context builder calls are mocked.
"""
from unittest.mock import MagicMock, patch, AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.briefing import router, get_db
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


class TestDailyBriefing:
    """Tests for POST /v1/briefing/daily."""

    @patch("gateway.routes.briefing.DailyBriefingAgent")
    @patch("gateway.routes.briefing.build_context")
    def test_post_daily_briefing(self, mock_ctx, mock_agent_cls):
        mock_ctx.return_value = {"profile": {"household": {}}}
        agent_instance = MagicMock()
        agent_instance.run = AsyncMock(return_value={
            "text": "Good morning! Today you have pasta for dinner.",
            "meta": {
                "briefing_type": "morning",
                "has_meal_plan": True,
                "has_routine": False,
                "has_chores": False,
                "sections": {"meals": "pasta"},
            },
        })
        agent_instance.generate_notification_text.return_value = {
            "title": "Good Morning",
            "body": "Pasta for dinner tonight",
        }
        mock_agent_cls.return_value = agent_instance

        client = _make_client(db=MagicMock())
        resp = client.post("/v1/briefing/daily", json={"time_of_day": "morning"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["briefing_type"] == "morning"
        assert body["has_meal_plan"] is True
        assert body["notification"]["title"] == "Good Morning"

    def test_daily_briefing_requires_auth(self):
        client = _make_client(authed=False, db=MagicMock())
        resp = client.post("/v1/briefing/daily", json={})
        assert resp.status_code == 401


class TestNotificationText:
    """Tests for GET /v1/briefing/notification-text."""

    @patch("gateway.routes.briefing.DailyBriefingAgent")
    @patch("gateway.routes.briefing.build_context")
    def test_get_notification_text(self, mock_ctx, mock_agent_cls):
        mock_ctx.return_value = {"profile": {}}
        agent_instance = MagicMock()
        agent_instance._gather_briefing_data.return_value = {
            "meals": "spaghetti",
            "routine": None,
            "chores": None,
        }
        agent_instance.generate_notification_text.return_value = {
            "title": "Evening Update",
            "body": "Tomorrow's meals are ready",
        }
        mock_agent_cls.return_value = agent_instance

        client = _make_client(db=MagicMock())
        resp = client.get("/v1/briefing/notification-text?time_of_day=evening")
        assert resp.status_code == 200
        body = resp.json()
        assert body["briefing_type"] == "evening"
        assert body["has_content"] is True

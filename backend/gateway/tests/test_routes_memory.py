"""Route-level tests for /v1/memory endpoints.

Uses a minimal FastAPI app with the memory router to avoid loading
the full app. Store calls are mocked at the module level.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.memory import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1/memory")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestProfile:
    """Tests for GET/PATCH /v1/memory/profile."""

    @patch("gateway.routes.memory.get_or_create_profile")
    def test_get_profile_returns_data(self, mock_get):
        mock_get.return_value = {
            "user_id": FAKE_USER_ID,
            "consent_ai": True,
            "consent_analytics": True,
            "household": {"adults": [{"name": "Me"}], "kids": []},
        }

        client = _make_client()
        resp = client.get("/v1/memory/profile")
        assert resp.status_code == 200
        body = resp.json()
        assert body["user_id"] == FAKE_USER_ID
        assert body["consent_ai"] is True

    @patch("gateway.routes.memory.analytics")
    @patch("gateway.routes.memory.onboarding_completed_total")
    @patch("gateway.routes.memory.update_profile")
    @patch("gateway.routes.memory.get_or_create_profile")
    def test_patch_profile_updates(self, mock_get, mock_update, mock_metric, mock_analytics):
        mock_get.return_value = {"consent_ai": True, "preferences": {}}
        mock_update.return_value = {
            "consent_ai": True,
            "consent_analytics": False,
            "preferences": {},
            "household": {"kids": []},
        }

        client = _make_client()
        resp = client.patch("/v1/memory/profile", json={"consent_analytics": False})
        assert resp.status_code == 200
        mock_update.assert_called_once()

    def test_profile_requires_auth(self):
        client = _make_client(authed=False)
        resp = client.get("/v1/memory/profile")
        assert resp.status_code == 401


class TestMemories:
    """Tests for memory CRUD endpoints."""

    @patch("gateway.routes.memory.query_memories")
    def test_query_memories(self, mock_query):
        mock_query.return_value = [
            {"id": 1, "kind": "fact", "key": "allergy", "value": {"food": "peanuts"}},
        ]

        client = _make_client()
        resp = client.post("/v1/memory/query", json={"limit": 10})
        assert resp.status_code == 200
        assert len(resp.json()["items"]) == 1

    @patch("gateway.routes.memory.upsert_memory", return_value=99)
    @patch("gateway.routes.memory.get_or_create_profile")
    def test_upsert_memory(self, mock_profile, mock_upsert):
        mock_profile.return_value = {"consent_ai": True}

        client = _make_client()
        resp = client.post(
            "/v1/memory/upsert",
            json={"kind": "fact", "value": {"food": "peanuts"}},
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == 99

"""Route-level tests for /v1/profile/knowledge endpoints.

Uses a minimal FastAPI app with the knowledge router to avoid loading
the full app. Knowledge graph service calls are mocked.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.knowledge import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestKnowledgeGraph:
    """Tests for GET /v1/profile/knowledge."""

    @patch("gateway.routes.knowledge.list_facts_for_user")
    def test_get_knowledge_returns_facts(self, mock_list_facts):
        """Knowledge endpoint returns structured facts."""
        mock_list_facts.return_value = [
            {
                "id": 1,
                "category": "diet",
                "summary": "Emma is allergic to peanuts",
                "subject": "Emma",
                "predicate": "allergic_to",
                "object": "peanuts",
                "confidence": 0.95,
                "created_at": "2025-01-01T00:00:00",
            },
        ]
        client = _make_client()
        resp = client.get("/v1/profile/knowledge")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 1
        assert body["facts"][0]["subject"] == "Emma"

    @patch("gateway.routes.knowledge.delete_memory", return_value=True)
    def test_delete_knowledge_fact(self, mock_delete):
        """Users can delete a specific knowledge fact."""
        client = _make_client()
        resp = client.delete("/v1/profile/knowledge/1")
        assert resp.status_code == 204
        mock_delete.assert_called_once_with(user_id=FAKE_USER_ID, mem_id=1)

    def test_knowledge_requires_auth(self):
        """Knowledge endpoints require authentication."""
        client = _make_client(authed=False)
        resp = client.get("/v1/profile/knowledge")
        assert resp.status_code == 401

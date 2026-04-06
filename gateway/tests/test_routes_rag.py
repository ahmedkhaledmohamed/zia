"""Route-level tests for /v1/rag endpoints.

Uses a minimal FastAPI app with the rag router to avoid loading
the full app. RAG retrieval and model router are mocked.
"""
from unittest.mock import MagicMock, AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.rag import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestRAGSearchRecipes:
    """Tests for GET /v1/rag/search/recipes."""

    @patch("gateway.routes.rag.search_recipes")
    @patch("gateway.routes.rag.ModelRouter")
    def test_search_returns_results(self, mock_router_cls, mock_search):
        """A valid search query returns structured results."""
        mock_instance = MagicMock()
        mock_instance.embed = AsyncMock(return_value=[[0.1] * 3072])
        mock_router_cls.return_value = mock_instance

        mock_search.return_value = [
            {"meta": {"title": "Pasta"}, "distance": 0.12, "kind": "recipe"},
        ]

        client = _make_client()
        resp = client.get("/v1/rag/search/recipes", params={"q": "pasta dinner"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["query"] == "pasta dinner"
        assert body["count"] == 1
        assert body["results"][0]["meta"]["title"] == "Pasta"

    @patch("gateway.routes.rag.search_all")
    @patch("gateway.routes.rag.ModelRouter")
    def test_search_all_endpoint(self, mock_router_cls, mock_search_all):
        """The /rag/search/all endpoint searches across all content."""
        mock_instance = MagicMock()
        mock_instance.embed = AsyncMock(return_value=[[0.1] * 3072])
        mock_router_cls.return_value = mock_instance
        mock_search_all.return_value = []

        client = _make_client()
        resp = client.get("/v1/rag/search/all", params={"q": "bedtime tips"})
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    def test_search_requires_auth(self):
        """RAG search endpoints require authentication."""
        client = _make_client(authed=False)
        resp = client.get("/v1/rag/search/recipes", params={"q": "pasta"})
        assert resp.status_code == 401

"""Route-level tests for /v1/conversations endpoints.

Uses a minimal FastAPI app with the conversations router to avoid loading
the full app. Store-layer functions are mocked.
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.conversations import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42

SAMPLE_CONVERSATION = {
    "id": 10,
    "title": "Meal ideas for picky eaters",
    "status": "active",
    "message_count": 5,
    "last_message_at": "2025-06-01T12:00:00",
    "created_at": "2025-06-01T11:00:00",
}

SAMPLE_MESSAGE = {
    "id": 100,
    "role": "user",
    "content": "What should I make for dinner?",
    "intent": "meal_planning",
    "artifact_id": None,
    "created_at": "2025-06-01T11:01:00",
}


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestListConversations:
    """Tests for GET /v1/conversations/."""

    @patch("gateway.routes.conversations.list_conversations", return_value=[])
    def test_list_empty(self, mock_list):
        client = _make_client()
        resp = client.get("/v1/conversations/")
        assert resp.status_code == 200
        assert resp.json() == []

    @patch("gateway.routes.conversations.list_conversations")
    def test_list_returns_conversations(self, mock_list):
        mock_list.return_value = [SAMPLE_CONVERSATION]
        client = _make_client()
        resp = client.get("/v1/conversations/")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["title"] == "Meal ideas for picky eaters"

    @patch("gateway.routes.conversations.list_conversations", return_value=[])
    def test_list_passes_status_filter(self, mock_list):
        client = _make_client()
        resp = client.get("/v1/conversations/?status=active")
        assert resp.status_code == 200
        mock_list.assert_called_once_with(FAKE_USER_ID, status="active", limit=20, offset=0)


class TestGetMessages:
    """Tests for GET /v1/conversations/{id}/messages."""

    @patch("gateway.routes.conversations.get_messages", return_value=[SAMPLE_MESSAGE])
    @patch("gateway.routes.conversations.get_conversation", return_value=SAMPLE_CONVERSATION)
    def test_get_messages(self, mock_conv, mock_msgs):
        client = _make_client()
        resp = client.get("/v1/conversations/10/messages")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["content"] == "What should I make for dinner?"

    @patch("gateway.routes.conversations.get_conversation", return_value=None)
    def test_get_messages_conversation_not_found(self, mock_conv):
        client = _make_client()
        resp = client.get("/v1/conversations/999/messages")
        assert resp.status_code == 404


class TestCreateConversation:
    """Tests for POST /v1/conversations/new."""

    @patch("gateway.routes.conversations.get_conversation", return_value=SAMPLE_CONVERSATION)
    @patch("gateway.routes.conversations.create_conversation", return_value=10)
    @patch("gateway.routes.conversations.archive_conversation")
    @patch("gateway.routes.conversations.list_conversations", return_value=[])
    def test_create_new_conversation(self, mock_list, mock_archive, mock_create, mock_get):
        client = _make_client()
        resp = client.post("/v1/conversations/new")
        assert resp.status_code == 200
        assert resp.json()["id"] == 10
        mock_create.assert_called_once_with(FAKE_USER_ID)


class TestDeleteConversation:
    """Tests for DELETE /v1/conversations/{id}."""

    @patch("gateway.routes.conversations.delete_conversation", return_value=True)
    def test_delete_success(self, mock_del):
        client = _make_client()
        resp = client.delete("/v1/conversations/10")
        assert resp.status_code == 200
        assert resp.json()["status"] == "deleted"

    @patch("gateway.routes.conversations.delete_conversation", return_value=False)
    def test_delete_not_found(self, mock_del):
        client = _make_client()
        resp = client.delete("/v1/conversations/999")
        assert resp.status_code == 404

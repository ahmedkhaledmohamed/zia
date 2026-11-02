"""Route-level tests for /v1/artifacts endpoints.

Uses a minimal FastAPI app with the artifacts router to avoid loading
the full app (which requires JWT keys at import time).
Store-layer functions are mocked since they use raw psycopg connections.
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.artifacts import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    """Build a lightweight test client with the artifacts router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


SAMPLE_ARTIFACT = {
    "id": 1,
    "user_id": FAKE_USER_ID,
    "artifact_type": "meal_plan",
    "title": "Weekly dinner plan",
    "payload": {"days": ["Mon", "Tue"]},
    "created_at": "2025-01-01T00:00:00",
}


class TestListArtifacts:
    """Tests for GET /v1/artifacts."""

    @patch("gateway.routes.artifacts.list_artifacts", return_value=[])
    def test_list_returns_empty(self, mock_list):
        client = _make_client()
        resp = client.get("/v1/artifacts")
        assert resp.status_code == 200
        assert resp.json() == []

    @patch("gateway.routes.artifacts.list_artifacts")
    def test_list_returns_artifacts(self, mock_list):
        mock_list.return_value = [SAMPLE_ARTIFACT]
        client = _make_client()
        resp = client.get("/v1/artifacts")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["title"] == "Weekly dinner plan"

    @patch("gateway.routes.artifacts.list_artifacts", return_value=[])
    def test_list_passes_type_filter(self, mock_list):
        client = _make_client()
        resp = client.get("/v1/artifacts?artifact_type=meal_plan")
        assert resp.status_code == 200
        mock_list.assert_called_once_with(
            user_id=FAKE_USER_ID, artifact_type="meal_plan", limit=50
        )

    def test_list_requires_auth(self):
        client = _make_client(authed=False)
        resp = client.get("/v1/artifacts")
        assert resp.status_code == 401


class TestCreateArtifact:
    """Tests for POST /v1/artifacts."""

    @patch("gateway.routes.artifacts.analytics")
    @patch("gateway.routes.artifacts.get_artifact", return_value=SAMPLE_ARTIFACT)
    @patch("gateway.routes.artifacts.create_artifact", return_value=1)
    def test_create_returns_artifact(self, mock_create, mock_get, mock_analytics):
        client = _make_client()
        resp = client.post(
            "/v1/artifacts",
            json={
                "artifact_type": "meal_plan",
                "title": "Weekly dinner plan",
                "payload": {"days": ["Mon", "Tue"]},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == 1
        assert body["artifact_type"] == "meal_plan"
        mock_create.assert_called_once()

    def test_create_requires_auth(self):
        client = _make_client(authed=False)
        resp = client.post(
            "/v1/artifacts",
            json={
                "artifact_type": "meal_plan",
                "title": "Test",
                "payload": {},
            },
        )
        assert resp.status_code == 401


class TestDeleteArtifact:
    """Tests for DELETE /v1/artifacts/{id}."""

    @patch("gateway.routes.artifacts.analytics")
    @patch("gateway.routes.artifacts.get_artifact", return_value=SAMPLE_ARTIFACT)
    @patch("gateway.routes.artifacts.delete_artifact", return_value=True)
    def test_delete_returns_204(self, mock_del, mock_get, mock_analytics):
        client = _make_client()
        resp = client.delete("/v1/artifacts/1")
        assert resp.status_code == 204
        mock_del.assert_called_once_with(artifact_id=1, user_id=FAKE_USER_ID)

    @patch("gateway.routes.artifacts.get_artifact", return_value=None)
    @patch("gateway.routes.artifacts.delete_artifact", return_value=False)
    def test_delete_not_found(self, mock_del, mock_get):
        client = _make_client()
        resp = client.delete("/v1/artifacts/999")
        assert resp.status_code == 404


@patch("gateway.routes.artifacts.get_artifact", return_value=SAMPLE_ARTIFACT)
@patch("gateway.routes.artifacts.create_artifact", return_value=1)
def test_save_request_identity_reaches_store(mock_create, mock_get):
    client = _make_client()
    request_id = "ccf8e781-a940-4552-80a0-a347d2508e07"
    response = client.post("/v1/artifacts", json={"artifact_type": "meal_plan", "title": "Dinner",
                           "payload": {}, "request_id": request_id})
    assert response.status_code == 200
    assert mock_create.call_args.kwargs["request_id"] == request_id


@patch("gateway.routes.artifacts.create_artifact")
def test_invalid_save_request_identity_never_reaches_store(mock_create):
    response = _make_client().post("/v1/artifacts", json={"artifact_type": "meal_plan", "title": "Dinner",
                                                    "payload": {}, "request_id": "not-an-operation-key"})
    assert response.status_code == 422
    mock_create.assert_not_called()


@patch("gateway.routes.artifacts.create_artifact")
def test_reused_identity_conflict_is_actionable(mock_create):
    from gateway.store.artifacts import ArtifactRequestConflict
    mock_create.side_effect = ArtifactRequestConflict("This save was already used for a different plan.")
    response = _make_client().post("/v1/artifacts", json={"artifact_type": "meal_plan", "title": "Dinner", "payload": {},
                                     "request_id": "ccf8e781-a940-4552-80a0-a347d2508e07"})
    assert response.status_code == 409
    assert "different plan" in response.json()["detail"]


def test_artifact_timestamp_contract_keeps_backend_precision_and_offset(monkeypatch):
    import json
    from datetime import datetime
    from pathlib import Path

    from gateway.store import artifacts as store

    fixture = json.loads((Path(__file__).resolve().parents[3]
                          / "contracts/fixtures/api_timestamp_contract.json").read_text())
    record = fixture["artifact"]
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (record["id"], record["user_id"], record["artifact_type"],
                                   record["title"], record["payload"], datetime.fromisoformat(record["created_at"]))
    monkeypatch.setattr(store, "get_connection", lambda: connection)
    monkeypatch.setattr(store, "get_household_user_ids", lambda user_id: [user_id])
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    app.dependency_overrides[get_current_user] = lambda: 1
    response = TestClient(app).get("/v1/artifacts/12")
    assert response.status_code == 200
    assert response.json() == record
    assert cursor.execute.call_args.args[1] == (12, [1])

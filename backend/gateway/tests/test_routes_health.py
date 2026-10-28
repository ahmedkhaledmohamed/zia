"""Route-level tests for /v1/health endpoint.

Uses a minimal FastAPI app with the health router to avoid loading
the full app (which requires JWT keys at import time).
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.health import router
from gateway.deps import get_db


def _make_client(db=None):
    """Build a lightweight test client with the health router."""
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestHealthRoute:
    """Tests for GET /v1/health."""

    def test_health_returns_200(self):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.get("/v1/health")
        assert resp.status_code == 200

    def test_health_contains_status_field(self):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.get("/v1/health")
        body = resp.json()
        assert "status" in body
        assert body["status"] == "healthy"

    def test_health_contains_database_field(self):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.get("/v1/health")
        body = resp.json()
        assert "database" in body
        assert body["database"] == "healthy"

    def test_health_reports_unhealthy_db_on_error(self):
        mock_db = MagicMock()
        mock_db.execute.side_effect = Exception("connection refused")
        client = _make_client(db=mock_db)
        resp = client.get("/v1/health")
        body = resp.json()
        assert resp.status_code == 200
        assert "unhealthy" in body["database"]

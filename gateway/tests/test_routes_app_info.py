"""Route-level tests for /v1/app-info endpoints.

Uses a minimal FastAPI app with the app_info router. No mocks needed
since these are public endpoints returning static data.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.app_info import router


def _make_client():
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    return TestClient(app)


class TestAppInfo:
    """Tests for GET /v1/app-info."""

    def test_get_app_info_returns_metadata(self):
        """App info endpoint returns name, version, and features."""
        client = _make_client()
        resp = client.get("/v1/app-info")
        assert resp.status_code == 200
        body = resp.json()
        assert body["name"] == "Zia"
        assert body["version"] == "1.6"
        assert body["app_store_url"].endswith("/id6754940890")
        assert len(body["features"]) > 0

    def test_app_info_no_auth_required(self):
        """App info is a public endpoint, no auth needed."""
        client = _make_client()
        # No auth headers — should still succeed
        resp = client.get("/v1/app-info")
        assert resp.status_code == 200

"""Route-level tests for /.well-known/apple-app-site-association endpoint.

Uses a minimal FastAPI app with the well_known router to avoid loading
the full app. Dependencies are stubbed via conftest.py.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.well_known import router


def _make_client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


class TestAppleAppSiteAssociation:
    """Tests for GET /.well-known/apple-app-site-association."""

    def test_returns_200(self):
        client = _make_client()
        resp = client.get("/.well-known/apple-app-site-association")
        assert resp.status_code == 200

    def test_content_type_is_json(self):
        client = _make_client()
        resp = client.get("/.well-known/apple-app-site-association")
        assert "application/json" in resp.headers["content-type"]

    def test_contains_applinks_structure(self):
        client = _make_client()
        resp = client.get("/.well-known/apple-app-site-association")
        body = resp.json()
        assert "applinks" in body
        assert "details" in body["applinks"]
        details = body["applinks"]["details"]
        assert len(details) >= 1
        assert "appID" in details[0]
        assert "paths" in details[0]
        assert "/join/*" in details[0]["paths"]

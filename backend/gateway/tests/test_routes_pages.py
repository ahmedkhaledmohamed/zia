"""Route-level tests for static HTML pages (support, privacy).

Uses a minimal FastAPI app with the pages router. No mocks needed
since these are pure HTML responses with no dependencies.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.pages import router


def _make_client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


class TestPages:
    """Tests for GET /support and GET /privacy."""

    def test_support_page_returns_html(self):
        """Support page returns 200 with HTML content."""
        client = _make_client()
        resp = client.get("/support")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "Zia Support" in resp.text

    def test_privacy_page_returns_html(self):
        """Privacy page returns 200 with HTML content."""
        client = _make_client()
        resp = client.get("/privacy")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "Privacy Policy" in resp.text

"""Route-level tests for /v1/grocery/instacart-format endpoint.

Uses a minimal FastAPI app with the grocery_delivery router to avoid
loading the full app. Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.grocery_delivery import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestInstacartFormat:
    """Tests for POST /v1/grocery/instacart-format."""

    @patch("gateway.routes.grocery_delivery.analytics")
    @patch("gateway.routes.grocery_delivery.get_affiliate_params", return_value={"ref": "zia"})
    @patch("gateway.routes.grocery_delivery.build_fallback_share_text", return_value="- pasta\n- tomatoes")
    @patch("gateway.routes.grocery_delivery.format_items_for_instacart", return_value=[{"name": "pasta", "query": "pasta"}])
    @patch("gateway.routes.grocery_delivery.build_instacart_url", return_value="https://instacart.com/store?items=pasta")
    def test_format_returns_instacart_url(self, mock_url, mock_fmt, mock_fb, mock_aff, mock_analytics):
        client = _make_client()
        resp = client.post(
            "/v1/grocery/instacart-format",
            json={"items": [{"name": "pasta", "quantity": "2 boxes"}]},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "instacart_url" in body
        assert body["instacart_url"].startswith("https://instacart.com")
        assert "affiliate_params" in body
        assert "fallback_share_text" in body

    def test_instacart_format_requires_auth(self):
        client = _make_client(authed=False)
        resp = client.post(
            "/v1/grocery/instacart-format",
            json={"items": [{"name": "milk"}]},
        )
        assert resp.status_code == 401

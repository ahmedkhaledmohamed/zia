"""Route-level tests for /v1/webhooks endpoints.

Uses a minimal FastAPI app with the webhooks router to avoid loading
the full app. External DB calls and analytics are mocked.
"""
import os
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.webhooks import router


def _make_client():
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    return TestClient(app)


class TestRevenueCatWebhook:
    """Tests for POST /v1/webhooks/revenuecat."""

    @patch("gateway.routes.webhooks.analytics")
    @patch("gateway.routes.webhooks._update_user_tier")
    @patch("gateway.routes.webhooks._resolve_user_id", return_value=42)
    @patch("gateway.routes.webhooks.REVENUECAT_WEBHOOK_AUTH", "")
    def test_valid_initial_purchase(self, mock_resolve, mock_update, mock_analytics):
        """A valid INITIAL_PURCHASE event updates the user tier."""
        client = _make_client()
        payload = {
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": "42",
                "product_id": "zia_plus_monthly",
                "entitlement_ids": ["plus"],
            }
        }
        resp = client.post("/v1/webhooks/revenuecat", json=payload)
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        mock_update.assert_called_once_with(42, "plus")

    @patch("gateway.routes.webhooks.REVENUECAT_WEBHOOK_AUTH", "secret123")
    def test_invalid_signature_rejected(self):
        """Request without valid auth header is rejected when auth is configured."""
        client = _make_client()
        payload = {
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": "42",
                "product_id": "zia_plus_monthly",
            }
        }
        resp = client.post(
            "/v1/webhooks/revenuecat",
            json=payload,
            headers={"Authorization": "Bearer wrong-key"},
        )
        assert resp.status_code == 401

    @patch("gateway.routes.webhooks.analytics")
    @patch("gateway.routes.webhooks._update_user_tier")
    @patch("gateway.routes.webhooks._resolve_user_id", return_value=42)
    @patch("gateway.routes.webhooks.REVENUECAT_WEBHOOK_AUTH", "")
    def test_expiration_sets_free_tier(self, mock_resolve, mock_update, mock_analytics):
        """An EXPIRATION event downgrades the user to free tier."""
        client = _make_client()
        payload = {
            "event": {
                "type": "EXPIRATION",
                "app_user_id": "42",
                "product_id": "zia_plus_monthly",
            }
        }
        resp = client.post("/v1/webhooks/revenuecat", json=payload)
        assert resp.status_code == 200
        mock_update.assert_called_once_with(42, "free")

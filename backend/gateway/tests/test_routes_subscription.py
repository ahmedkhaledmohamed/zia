"""Tests for /v1/subscription/* — paywall config and quota endpoints.

Validates auth gating, paywall configuration shape, quota check logic,
feature access gating, and preflight subscription state.
"""
import pytest
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.subscription import router as subscription_router
from gateway.auth.dependencies import get_current_user
from gateway.routes.subscription import get_db


# ---------------------------------------------------------------------------
# Minimal FastAPI app for testing
# ---------------------------------------------------------------------------

app = FastAPI()
app.include_router(subscription_router, prefix="/v1")

_mock_db = MagicMock()

def _override_db():
    return _mock_db

app.dependency_overrides[get_db] = _override_db


def _override_user():
    return 1

def _apply_auth():
    app.dependency_overrides[get_current_user] = _override_user

def _clear_auth():
    app.dependency_overrides.pop(get_current_user, None)


client = TestClient(app)


# ---------------------------------------------------------------------------
# Shared mock helpers
# ---------------------------------------------------------------------------

def _quota_response(allowed=True, remaining=3, limit=5, used=2, tier="free"):
    return {
        "allowed": allowed,
        "tier": tier,
        "is_premium": tier in ("plus", "pro", "premium", "founder"),
        "limit": limit,
        "used": used,
        "remaining": remaining,
        "resets_at": "2026-04-07T00:00:00Z",
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPaywallConfig:
    """1. GET /subscription/config returns paywall configuration."""

    def test_config_returns_200_without_auth(self):
        """Config endpoint is public, no auth needed."""
        _clear_auth()
        resp = client.get("/v1/subscription/config")
        assert resp.status_code == 200

    def test_config_contains_features_and_tiers(self):
        resp = client.get("/v1/subscription/config")
        data = resp.json()
        assert "features" in data
        assert len(data["features"]) > 0
        assert "tiers" in data
        assert data["tiers"] == {}
        assert data["purchases_enabled"] is False
        assert data["all_features_included"] is True

    def test_config_contains_legal_urls(self):
        resp = client.get("/v1/subscription/config")
        data = resp.json()
        assert "terms_url" in data and data["terms_url"].startswith("http")
        assert "privacy_url" in data and data["privacy_url"].startswith("http")
        assert data["apple_disclosure"] == ""

    def test_config_contains_display_fields(self):
        resp = client.get("/v1/subscription/config")
        data = resp.json()
        assert data["default_plan"] == ""
        assert data["default_tier"] == "free"
        assert "headline" in data
        assert "subheadline" in data
        assert "cta_text" in data


class TestQuotaCheck:
    """2 & 3. GET /subscription/quota-check returns quota info."""

    def setup_method(self):
        _apply_auth()

    def test_quota_check_returns_quota_info(self):
        with (
            patch("gateway.routes.subscription.check_weekly_quota", return_value=_quota_response()),
            patch("gateway.routes.subscription.analytics.capture"),
        ):
            resp = client.get("/v1/subscription/quota-check?action=ai_plans")
            assert resp.status_code == 200
            data = resp.json()
            assert data["tier"] == "free"
            assert data["allowed"] is True
            assert data["remaining"] == 3
            assert data["limit"] == 5

    def test_quota_exhausted_shows_banner(self):
        with (
            patch(
                "gateway.routes.subscription.check_weekly_quota",
                return_value=_quota_response(allowed=False, remaining=0, used=5),
            ),
            patch("gateway.routes.subscription.analytics.capture"),
        ):
            resp = client.get("/v1/subscription/quota-check?action=ai_plans")
            data = resp.json()
            assert data["show_exhausted"] is True
            assert data["banner_text"] is not None
            assert "used all" in data["banner_text"]

    def test_quota_low_shows_banner(self):
        with (
            patch(
                "gateway.routes.subscription.check_weekly_quota",
                return_value=_quota_response(remaining=1, used=4),
            ),
            patch("gateway.routes.subscription.analytics.capture"),
        ):
            resp = client.get("/v1/subscription/quota-check?action=ai_plans")
            data = resp.json()
            assert data["show_banner"] is True
            assert data["banner_text"] is not None

    def test_invalid_action_returns_400(self):
        resp = client.get("/v1/subscription/quota-check?action=invalid_action")
        assert resp.status_code == 400

    def test_quota_check_requires_auth(self):
        _clear_auth()
        resp = client.get("/v1/subscription/quota-check?action=ai_plans")
        assert resp.status_code == 401


class TestCanAccess:
    """4. GET /subscription/can-access returns feature access boolean."""

    def setup_method(self):
        _apply_auth()

    def test_feature_access_allowed(self):
        with patch(
            "gateway.routes.subscription.can_access_feature",
            return_value={"allowed": True, "tier": "plus", "required_tier": None, "upgrade_message": None},
        ):
            resp = client.get("/v1/subscription/can-access?feature=routine_run")
            assert resp.status_code == 200
            assert resp.json()["allowed"] is True

    def test_feature_access_denied(self):
        with patch(
            "gateway.routes.subscription.can_access_feature",
            return_value={
                "allowed": False,
                "tier": "free",
                "required_tier": "plus",
                "upgrade_message": "Upgrade to Plus to unlock Routine Run Mode.",
            },
        ):
            resp = client.get("/v1/subscription/can-access?feature=routine_run")
            assert resp.status_code == 200
            data = resp.json()
            assert data["allowed"] is False
            assert data["required_tier"] == "plus"
            assert "Upgrade" in data["upgrade_message"]

    def test_agent_access(self):
        with patch(
            "gateway.routes.subscription.can_access_agent",
            return_value={"allowed": False, "tier": "free", "required_tier": "plus", "upgrade_message": "Upgrade."},
        ):
            resp = client.get("/v1/subscription/can-access?agent=activities")
            assert resp.status_code == 200
            assert resp.json()["allowed"] is False

    def test_no_param_returns_400(self):
        resp = client.get("/v1/subscription/can-access")
        assert resp.status_code == 400

    def test_can_access_requires_auth(self):
        _clear_auth()
        resp = client.get("/v1/subscription/can-access?feature=routine_run")
        assert resp.status_code == 401


class TestPreflight:
    """5. GET /subscription/preflight returns full subscription state."""

    def setup_method(self):
        _apply_auth()

    def test_preflight_returns_all_quotas(self):
        with (
            patch("gateway.routes.subscription.get_user_tier", return_value="free"),
            patch(
                "gateway.routes.subscription.check_weekly_quota",
                return_value=_quota_response(),
            ),
        ):
            resp = client.get("/v1/subscription/preflight")
            assert resp.status_code == 200
            data = resp.json()
            assert data["tier"] == "free"
            assert data["is_premium"] is True
            assert "ai_plans" in data["quotas"]
            assert "chat_messages" in data["quotas"]
            assert "saved_artifacts" in data["quotas"]

    def test_preflight_premium_user(self):
        with (
            patch("gateway.routes.subscription.get_user_tier", return_value="plus"),
            patch(
                "gateway.routes.subscription.check_weekly_quota",
                return_value=_quota_response(tier="plus", limit=-1, remaining=-1),
            ),
        ):
            resp = client.get("/v1/subscription/preflight")
            data = resp.json()
            assert data["is_premium"] is True
            assert data["show_paywall_prompt"] is False

    def test_preflight_requires_auth(self):
        _clear_auth()
        resp = client.get("/v1/subscription/preflight")
        assert resp.status_code == 401

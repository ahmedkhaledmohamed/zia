"""Route-level tests for /v1/admin endpoints.

Uses a minimal FastAPI app with the admin router to avoid loading
the full app. DB, Redis, and experiment config are mocked.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.admin.router import router
from gateway.admin.deps import require_admin
from gateway.auth.dependencies import get_current_user

FAKE_ADMIN_ID = 1


def _make_client(*, admin: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1/admin")
    if admin:
        app.dependency_overrides[require_admin] = lambda: FAKE_ADMIN_ID
        app.dependency_overrides[get_current_user] = lambda: FAKE_ADMIN_ID
    return TestClient(app)


class TestAdminExperiments:
    """Tests for GET /v1/admin/experiments."""

    @patch("gateway.admin.router.load_experiments")
    def test_experiments_returns_config(self, mock_load):
        """Experiments endpoint returns current experiment config."""
        mock_exp = MagicMock()
        mock_exp.model_dump.return_value = {
            "name": "test_exp",
            "variants": ["control", "treatment"],
            "weights": [50, 50],
        }
        mock_load.return_value = {"test_exp": mock_exp}

        client = _make_client()
        resp = client.get("/v1/admin/experiments")
        assert resp.status_code == 200
        body = resp.json()
        assert "test_exp" in body["experiments"]
        assert "online_eval_sample_pct" in body


class TestAdminHealthz:
    """Tests for GET /v1/admin/healthz."""

    @patch("gateway.admin.router._redis")
    @patch("gateway.admin.router.engine")
    def test_healthz_returns_status(self, mock_engine, mock_redis_fn):
        """Health check returns system dependency status."""
        mock_conn = MagicMock()
        mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

        mock_redis_fn.return_value.ping.return_value = True

        client = _make_client()
        resp = client.get("/v1/admin/healthz")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] in ("ok", "degraded")
        assert "checks" in body


class TestAdminAuth:
    """Tests for admin auth requirement."""

    def test_admin_endpoint_rejects_non_admin(self):
        """Non-admin users get 403 from admin endpoints."""
        client = _make_client(admin=False)
        resp = client.get("/v1/admin/experiments")
        # Without override, get_current_user raises 401; actual admin check is 403
        assert resp.status_code in (401, 403, 422)

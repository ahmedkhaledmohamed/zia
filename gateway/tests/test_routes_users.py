"""Route-level tests for /v1/users endpoint (legacy, deprecated).

The users router has all endpoints commented out for security reasons.
These tests verify that the router exists but exposes no active endpoints.
Dependencies are stubbed via conftest.py.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.users import router


def _make_client():
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    return TestClient(app)


class TestUsersLegacy:
    """Tests for legacy /v1/users endpoints (all disabled)."""

    def test_upsert_endpoint_is_removed(self):
        """POST /v1/users/upsert should 404/405 since it was commented out."""
        client = _make_client()
        resp = client.post(
            "/v1/users/upsert",
            json={"apple_sub": "sub_123"},
        )
        # Endpoint is commented out, so it should not be found
        assert resp.status_code in (404, 405)

    def test_router_has_no_active_routes(self):
        """The users router should have no active route handlers."""
        assert len(router.routes) == 0

    def test_router_tagged_as_users(self):
        """The router should still be tagged for documentation purposes."""
        assert "users" in router.tags

"""Route-level tests for /v1/auth/magic-link endpoints.

Uses a minimal FastAPI app with the magic_link router to avoid loading
the full app. Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.magic_link import router
from gateway.rate_limit import rate_limiter


def _make_client(*, db=None):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    # Override the rate limiter dependency to be a no-op
    app.dependency_overrides[rate_limiter] = lambda: None
    if db is not None:
        from gateway.routes.magic_link import get_db
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestRequestMagicLink:
    """Tests for POST /v1/auth/magic-link/request."""

    @patch("gateway.routes.magic_link.send_magic_link_email")
    @patch("gateway.routes.magic_link.generate_magic_token", return_value="tok_abc123")
    def test_request_returns_success_message(self, mock_gen, mock_send):
        client = _make_client()
        resp = client.post(
            "/v1/auth/magic-link/request",
            json={"email": "parent@example.com"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "message" in body
        assert "sent" in body["message"].lower() or "sign-in link" in body["message"].lower()
        mock_gen.assert_called_once()
        mock_send.assert_called_once()


class TestVerifyMagicLink:
    """Tests for POST /v1/auth/magic-link/verify."""

    @patch("gateway.routes.magic_link.analytics")
    @patch("gateway.routes.magic_link.mint_jwt", return_value="jwt_xyz")
    @patch("gateway.routes.magic_link.verify_magic_token", return_value="parent@example.com")
    def test_verify_valid_token_returns_jwt(self, mock_verify, mock_mint, mock_analytics):
        mock_db = MagicMock()
        mock_user = MagicMock()
        mock_user.id = 7
        mock_user.email = "parent@example.com"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        client = _make_client(db=mock_db)
        resp = client.post(
            "/v1/auth/magic-link/verify",
            json={"token": "tok_abc123"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["user_id"] == 7
        assert body["jwt"] == "jwt_xyz"

    @patch("gateway.routes.magic_link.verify_magic_token", side_effect=ValueError("Expired or invalid token"))
    def test_verify_expired_token_returns_401(self, mock_verify):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.post(
            "/v1/auth/magic-link/verify",
            json={"token": "expired_tok"},
        )
        assert resp.status_code == 401
        assert "expired" in resp.json()["detail"].lower() or "invalid" in resp.json()["detail"].lower()

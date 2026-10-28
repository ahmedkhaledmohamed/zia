"""Route-level tests for /v1/auth endpoints.

Uses a minimal FastAPI app with the auth router to avoid loading
the full app. External verification and DB calls are mocked.
"""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.auth import router, get_db
from gateway.auth.dependencies import get_current_user
from gateway.rate_limit import rate_limiter

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True, db=None):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    # Disable rate limiter for tests
    app.dependency_overrides[rate_limiter] = lambda: None
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    if db is not None:
        app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


class TestAppleSignIn:
    """Tests for POST /v1/auth/apple."""

    @patch("gateway.routes.auth.analytics")
    @patch("gateway.routes.auth.mint_jwt", return_value="fake.jwt.token")
    @patch("gateway.routes.auth.verify_apple_identity_token", return_value="apple-sub-123")
    def test_apple_signin_new_user(self, mock_verify, mock_mint, mock_analytics):
        mock_db = MagicMock()
        # No existing user found -> creates new one
        mock_query = mock_db.query.return_value.filter_by.return_value
        mock_query.first.return_value = None
        # After db.add + commit + refresh, user.id should be set
        mock_db.refresh.side_effect = lambda u: setattr(u, "id", FAKE_USER_ID)

        client = _make_client(db=mock_db)
        resp = client.post("/v1/auth/apple", json={"id_token": "apple-token-abc"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["jwt"] == "fake.jwt.token"
        assert body["user_id"] == FAKE_USER_ID

    @patch("gateway.routes.auth.analytics")
    @patch("gateway.routes.auth.mint_jwt", return_value="fake.jwt.token")
    @patch("gateway.routes.auth.verify_apple_identity_token", return_value="apple-sub-123")
    def test_apple_signin_existing_user(self, mock_verify, mock_mint, mock_analytics):
        mock_db = MagicMock()
        existing_user = MagicMock()
        existing_user.id = FAKE_USER_ID
        mock_db.query.return_value.filter_by.return_value.first.return_value = existing_user

        client = _make_client(db=mock_db)
        resp = client.post("/v1/auth/apple", json={"id_token": "apple-token-abc"})
        assert resp.status_code == 200
        assert resp.json()["user_id"] == FAKE_USER_ID

    @patch("gateway.routes.auth.verify_apple_identity_token", side_effect=Exception("Bad token"))
    def test_apple_signin_invalid_token(self, mock_verify):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.post("/v1/auth/apple", json={"id_token": "bad-token"})
        assert resp.status_code == 401
        assert "Apple verification failed" in resp.json()["detail"]


class TestRefreshToken:
    """Tests for POST /v1/auth/refresh-v2."""

    @patch("gateway.routes.auth.mint_jwt", return_value="new.jwt.token")
    @patch("gateway.routes.auth.verify_jwt", return_value={"sub": str(FAKE_USER_ID)})
    def test_refresh_valid_token(self, mock_verify, mock_mint):
        mock_db = MagicMock()
        mock_user = MagicMock()
        mock_user.id = FAKE_USER_ID
        mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

        client = _make_client(db=mock_db)
        resp = client.post("/v1/auth/refresh-v2", json={"current_token": "old.jwt"})
        assert resp.status_code == 200
        assert resp.json()["jwt"] == "new.jwt.token"

    @patch("gateway.routes.auth.verify_jwt", side_effect=Exception("Invalid"))
    def test_refresh_invalid_token(self, mock_verify):
        mock_db = MagicMock()
        client = _make_client(db=mock_db)
        resp = client.post("/v1/auth/refresh-v2", json={"current_token": "garbage"})
        assert resp.status_code == 401

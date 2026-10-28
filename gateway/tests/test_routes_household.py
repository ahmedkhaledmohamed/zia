"""Route-level tests for /v1/household endpoints.

Uses a minimal FastAPI app with the household sharing router to avoid loading
the full app. Database calls are mocked at the get_connection context-manager level.
Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.household_sharing import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestCreateInvite:
    """Tests for POST /v1/household/invite."""

    @patch("gateway.routes.household_sharing.analytics")
    @patch("gateway.routes.household_sharing.get_connection")
    @patch("gateway.routes.household_sharing._get_user_household")
    def test_create_invite_success(self, mock_household, mock_conn, mock_analytics):
        mock_household.return_value = {
            "household_id": 1,
            "role": "owner",
            "owner_user_id": FAKE_USER_ID,
        }
        cur = MagicMock()
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        client = _make_client()
        resp = client.post("/v1/household/invite")
        assert resp.status_code == 200
        body = resp.json()
        assert "invite_code" in body
        assert "invite_url" in body
        assert "expires_at" in body

    @patch("gateway.routes.household_sharing._get_user_household")
    def test_create_invite_no_household(self, mock_household):
        mock_household.return_value = None
        client = _make_client()
        resp = client.post("/v1/household/invite")
        assert resp.status_code == 404

    @patch("gateway.routes.household_sharing._get_user_household")
    def test_create_invite_not_owner(self, mock_household):
        mock_household.return_value = {
            "household_id": 1,
            "role": "member",
            "owner_user_id": 99,
        }
        client = _make_client()
        resp = client.post("/v1/household/invite")
        assert resp.status_code == 403


class TestPreviewInvite:
    """Tests for GET /v1/household/invite/{code} (no auth required)."""

    @patch("gateway.routes.household_sharing.get_connection")
    def test_preview_valid_invite(self, mock_conn):
        # Use naive datetime (no tzinfo) to match psycopg's default behaviour;
        # the route code adds tzinfo via .replace() when tzinfo is None.
        expires = datetime.utcnow() + timedelta(days=7)

        # Each `with get_connection() as connection, connection.cursor() as cur:` block gets its own cursor
        cur1 = MagicMock()
        cur1.fetchone.return_value = (1, "pending", expires, FAKE_USER_ID, 1)
        cur2 = MagicMock()
        cur2.fetchone.return_value = (None,)

        ctx1 = MagicMock()
        ctx1.__enter__ = MagicMock(return_value=cur1)
        ctx1.__exit__ = MagicMock(return_value=False)
        ctx2 = MagicMock()
        ctx2.__enter__ = MagicMock(return_value=cur2)
        ctx2.__exit__ = MagicMock(return_value=False)

        # Each get_connection() call returns a fresh connection mock
        conn1 = MagicMock()
        conn1.__enter__.return_value = conn1
        conn1.cursor.return_value = ctx1
        conn2 = MagicMock()
        conn2.__enter__.return_value = conn2
        conn2.cursor.return_value = ctx2
        mock_conn.side_effect = [conn1, conn2]

        client = _make_client(authed=False)
        resp = client.get("/v1/household/invite/ABCD1234")
        assert resp.status_code == 200
        body = resp.json()
        assert body["household_id"] == 1
        assert body["status"] == "pending"

    @patch("gateway.routes.household_sharing.get_connection")
    def test_preview_invite_not_found(self, mock_conn):
        cur = MagicMock()
        cur.fetchone.return_value = None
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn.return_value.__enter__.return_value.cursor.return_value = ctx

        client = _make_client(authed=False)
        resp = client.get("/v1/household/invite/BADCODE")
        assert resp.status_code == 404


class TestJoinHousehold:
    """Tests for POST /v1/household/join/{code}."""

    @patch("gateway.routes.household_sharing.analytics")
    @patch("gateway.routes.household_sharing._touch_household")
    @patch("gateway.routes.household_sharing.get_connection")
    @patch("gateway.routes.household_sharing._get_user_household", return_value=None)
    def test_join_success(self, mock_existing, mock_conn, mock_touch, mock_analytics):
        expires = datetime.now(timezone.utc) + timedelta(days=7)
        cur = MagicMock()
        cur.fetchone.return_value = (1, 5, "pending", expires)  # invite row
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
        mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)

        client = _make_client()
        resp = client.post("/v1/household/join/ABCD1234")
        assert resp.status_code == 200
        assert resp.json()["status"] == "joined"

    @patch("gateway.routes.household_sharing._get_user_household")
    def test_join_already_in_household(self, mock_existing):
        mock_existing.return_value = {
            "household_id": 99,
            "role": "member",
            "owner_user_id": 1,
        }
        client = _make_client()
        resp = client.post("/v1/household/join/ABCD1234")
        assert resp.status_code == 409

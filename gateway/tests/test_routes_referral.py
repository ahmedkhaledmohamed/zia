"""Route-level tests for /v1/referral endpoints.

Uses a minimal FastAPI app with the referral router to avoid loading
the full app. Database calls are mocked at the get_connection context-manager level.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.referral import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42
OTHER_USER_ID = 99


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


def _mock_cursor(mock_conn):
    """Helper to set up a mock cursor via the get_connection() context manager."""
    cur = MagicMock()
    mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    mock_conn.return_value.__enter__.return_value.cursor.return_value.__exit__ = MagicMock(return_value=False)
    return cur


class TestGetReferralCode:
    """Tests for GET /v1/referral/code."""

    @patch("gateway.routes.referral.analytics")
    @patch("gateway.routes.referral.get_connection")
    def test_returns_existing_code(self, mock_conn, mock_analytics):
        """GET /code returns existing pending code."""
        cur = _mock_cursor(mock_conn)
        cur.fetchone.return_value = ("ABCD1234",)

        client = _make_client()
        resp = client.get("/v1/referral/code")
        assert resp.status_code == 200
        assert resp.json()["referral_code"] == "ABCD1234"

    @patch("gateway.routes.referral.analytics")
    @patch("gateway.routes.referral.get_connection")
    def test_creates_new_code(self, mock_conn, mock_analytics):
        """GET /code creates a new code when none exists."""
        # First call: no existing code; second call: insert
        cur1 = MagicMock()
        cur1.fetchone.return_value = None
        ctx1 = MagicMock()
        ctx1.__enter__ = MagicMock(return_value=cur1)
        ctx1.__exit__ = MagicMock(return_value=False)

        cur2 = MagicMock()
        ctx2 = MagicMock()
        ctx2.__enter__ = MagicMock(return_value=cur2)
        ctx2.__exit__ = MagicMock(return_value=False)

        conn1 = MagicMock()
        conn1.__enter__.return_value = conn1
        conn1.cursor.return_value = ctx1
        conn2 = MagicMock()
        conn2.__enter__.return_value = conn2
        conn2.cursor.return_value = ctx2
        mock_conn.side_effect = [conn1, conn2]

        client = _make_client()
        resp = client.get("/v1/referral/code")
        assert resp.status_code == 200
        code = resp.json()["referral_code"]
        assert len(code) == 8

    @patch("gateway.routes.referral.analytics")
    @patch("gateway.routes.referral.get_connection")
    def test_repeat_call_returns_same_code(self, mock_conn, mock_analytics):
        """GET /code returns the same code on repeat calls."""
        cur = _mock_cursor(mock_conn)
        cur.fetchone.return_value = ("SAMECODE",)

        client = _make_client()
        resp1 = client.get("/v1/referral/code")
        resp2 = client.get("/v1/referral/code")
        assert resp1.json()["referral_code"] == resp2.json()["referral_code"]

    def test_requires_auth(self):
        """GET /code without auth returns 422 (missing dependency)."""
        client = _make_client(authed=False)
        resp = client.get("/v1/referral/code")
        assert resp.status_code == 401


class TestRedeemReferral:
    """Tests for POST /v1/referral/redeem."""

    @patch("gateway.routes.referral.analytics")
    @patch("gateway.routes.referral.get_connection")
    def test_redeem_valid_code(self, mock_conn, mock_analytics):
        """POST /redeem with a valid code succeeds."""
        # First call: lookup; second call: update
        cur1 = MagicMock()
        cur1.fetchone.return_value = (1, OTHER_USER_ID, "pending")
        ctx1 = MagicMock()
        ctx1.__enter__ = MagicMock(return_value=cur1)
        ctx1.__exit__ = MagicMock(return_value=False)

        cur2 = MagicMock()
        ctx2 = MagicMock()
        ctx2.__enter__ = MagicMock(return_value=cur2)
        ctx2.__exit__ = MagicMock(return_value=False)

        conn1 = MagicMock()
        conn1.__enter__.return_value = conn1
        conn1.cursor.return_value = ctx1
        conn2 = MagicMock()
        conn2.__enter__.return_value = conn2
        conn2.cursor.return_value = ctx2
        mock_conn.side_effect = [conn1, conn2]

        client = _make_client()
        resp = client.post("/v1/referral/redeem", json={"code": "VALIDCODE"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "redeemed"
        assert body["referrer_rewarded"] is True
        assert body["referee_rewarded"] is True

    @patch("gateway.routes.referral.get_connection")
    def test_redeem_own_code_fails(self, mock_conn):
        """POST /redeem with own code returns 400."""
        cur = _mock_cursor(mock_conn)
        cur.fetchone.return_value = (1, FAKE_USER_ID, "pending")

        client = _make_client()
        resp = client.post("/v1/referral/redeem", json={"code": "MYOWNCODE"})
        assert resp.status_code == 400
        assert "own referral" in resp.json()["detail"].lower()

    @patch("gateway.routes.referral.get_connection")
    def test_redeem_invalid_code_fails(self, mock_conn):
        """POST /redeem with invalid code returns 404."""
        cur = _mock_cursor(mock_conn)
        cur.fetchone.return_value = None

        client = _make_client()
        resp = client.post("/v1/referral/redeem", json={"code": "BADCODE"})
        assert resp.status_code == 404

    @patch("gateway.routes.referral.get_connection")
    def test_redeem_already_redeemed_fails(self, mock_conn):
        """POST /redeem with already-redeemed code returns 409."""
        cur = _mock_cursor(mock_conn)
        cur.fetchone.return_value = (1, OTHER_USER_ID, "redeemed")

        client = _make_client()
        resp = client.post("/v1/referral/redeem", json={"code": "USEDCODE"})
        assert resp.status_code == 409

    def test_redeem_requires_auth(self):
        """POST /redeem without auth returns 422."""
        client = _make_client(authed=False)
        resp = client.post("/v1/referral/redeem", json={"code": "WHATEVER"})
        assert resp.status_code == 401


class TestReferralStats:
    """Tests for GET /v1/referral/stats."""

    @patch("gateway.routes.referral.get_connection")
    def test_stats_returns_counts(self, mock_conn):
        """GET /stats returns correct counts."""
        cur1 = MagicMock()
        cur1.fetchone.return_value = (5,)
        ctx1 = MagicMock()
        ctx1.__enter__ = MagicMock(return_value=cur1)
        ctx1.__exit__ = MagicMock(return_value=False)

        cur2 = MagicMock()
        cur2.fetchone.return_value = (3,)
        ctx2 = MagicMock()
        ctx2.__enter__ = MagicMock(return_value=cur2)
        ctx2.__exit__ = MagicMock(return_value=False)

        conn1 = MagicMock()
        conn1.__enter__.return_value = conn1
        conn1.cursor.return_value = ctx1
        conn2 = MagicMock()
        conn2.__enter__.return_value = conn2
        conn2.cursor.return_value = ctx2
        mock_conn.side_effect = [conn1, conn2]

        client = _make_client()
        resp = client.get("/v1/referral/stats")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_sent"] == 5
        assert body["total_redeemed"] == 3
        assert body["months_earned"] == 3

    def test_stats_requires_auth(self):
        """GET /stats without auth returns 422."""
        client = _make_client(authed=False)
        resp = client.get("/v1/referral/stats")
        assert resp.status_code == 401

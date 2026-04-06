"""Route-level tests for /v1/routine-runs endpoints.

Uses a minimal FastAPI app with the routine-runs router to avoid loading
the full app. Store calls are mocked at the module level.
"""
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from gateway.routes.routine_runs import router
from gateway.auth.dependencies import get_current_user

FAKE_USER_ID = 42


def _make_client(*, authed: bool = True):
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    if authed:
        app.dependency_overrides[get_current_user] = lambda: FAKE_USER_ID
    return TestClient(app)


class TestStartRun:
    """Tests for POST /v1/routine-runs/start."""

    @patch("gateway.routes.routine_runs.start_routine_run", return_value=1)
    def test_start_run_success(self, mock_start):
        client = _make_client()
        resp = client.post(
            "/v1/routine-runs/start",
            json={"routine_type": "bedtime", "total_steps": 5},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["run_id"] == 1
        assert body["status"] == "in_progress"

    @patch("gateway.routes.routine_runs.start_routine_run", return_value=None)
    def test_start_run_failure(self, mock_start):
        client = _make_client()
        resp = client.post(
            "/v1/routine-runs/start",
            json={"routine_type": "bedtime", "total_steps": 5},
        )
        assert resp.status_code == 500


class TestStepProgress:
    """Tests for POST /v1/routine-runs/{run_id}/step."""

    @patch("gateway.routes.routine_runs.update_step_progress")
    def test_step_update_success(self, mock_update):
        mock_update.return_value = {"step_order": 0, "action": "complete", "ok": True}

        client = _make_client()
        resp = client.post(
            "/v1/routine-runs/1/step",
            json={"step_order": 0, "action": "complete"},
        )
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    @patch("gateway.routes.routine_runs.update_step_progress")
    def test_step_update_not_found(self, mock_update):
        mock_update.return_value = {"error": "Run not found"}

        client = _make_client()
        resp = client.post(
            "/v1/routine-runs/999/step",
            json={"step_order": 0, "action": "complete"},
        )
        assert resp.status_code == 404


class TestCompleteRun:
    """Tests for POST /v1/routine-runs/{run_id}/complete."""

    @patch("gateway.routes.routine_runs.analytics")
    @patch("gateway.routes.routine_runs.complete_routine_run")
    def test_complete_run_success(self, mock_complete, mock_analytics):
        mock_complete.return_value = {
            "status": "completed",
            "steps_completed": 5,
            "total_steps": 5,
        }

        client = _make_client()
        resp = client.post(
            "/v1/routine-runs/1/complete",
            json={"rating": 4, "notes": "went well"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"


class TestActiveRun:
    """Tests for GET /v1/routine-runs/active."""

    @patch("gateway.routes.routine_runs.get_active_run")
    def test_get_active_run_exists(self, mock_active):
        mock_active.return_value = {
            "run_id": 1,
            "routine_type": "bedtime",
            "current_step": 2,
        }

        client = _make_client()
        resp = client.get("/v1/routine-runs/active")
        assert resp.status_code == 200
        assert resp.json()["active_run"]["run_id"] == 1

    @patch("gateway.routes.routine_runs.get_active_run", return_value=None)
    def test_get_active_run_none(self, mock_active):
        client = _make_client()
        resp = client.get("/v1/routine-runs/active")
        assert resp.status_code == 200
        assert resp.json()["active_run"] is None

"""Store-layer tests for routine_runs functions.

Tests start_routine_run, update_step_progress, complete_routine_run,
and get_routine_stats without a live database -- psycopg is stubbed
by conftest.py.
"""
import json
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from gateway.store.routine_runs import (
    start_routine_run,
    update_step_progress,
    complete_routine_run,
    get_routine_stats,
)


def _mock_conn_with_returning(returning_value):
    cur = MagicMock()
    cur.fetchone.return_value = returning_value
    cur.fetchall.return_value = []
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=cur)
    ctx.__exit__ = MagicMock(return_value=False)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = ctx
    mock_conn.__enter__.return_value = mock_conn
    return mock_conn


class TestStartRoutineRun:
    """Tests for start_routine_run."""

    @patch("gateway.store.routine_runs.get_connection")
    def test_start_returns_run_id(self, mock_conn_fn):
        mock_conn_fn.return_value = _mock_conn_with_returning((101,))

        run_id = start_routine_run(
            user_id=1,
            artifact_id=5,
            routine_type="bedtime",
            total_steps=4,
        )

        assert run_id == 101


class TestUpdateStepProgress:
    """Tests for update_step_progress."""

    @patch("gateway.store.routine_runs.get_connection")
    def test_complete_step_increments_count(self, mock_conn_fn):
        # First fetchone returns current run state
        cur = MagicMock()
        cur.fetchone.return_value = (
            json.dumps([]),  # step_times
            0,               # steps_completed
            4,               # total_steps
            "in_progress",   # status
        )
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = update_step_progress(
            run_id=101, user_id=1, step_order=0, action="complete"
        )

        assert result["steps_completed"] == 1
        assert result["status"] == "in_progress"

    @patch("gateway.store.routine_runs.get_connection")
    def test_run_not_found_returns_error(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = None
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = update_step_progress(
            run_id=999, user_id=1, step_order=0, action="start"
        )

        assert "error" in result

    @patch("gateway.store.routine_runs.get_connection")
    def test_skip_step_marks_as_skipped(self, mock_conn_fn):
        cur = MagicMock()
        cur.fetchone.return_value = (
            json.dumps([]),
            1,
            4,
            "in_progress",
        )
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = update_step_progress(
            run_id=101, user_id=1, step_order=1, action="skip"
        )

        assert result["steps_completed"] == 2
        skipped_entry = next(
            s for s in result["step_times"] if s["step_order"] == 1
        )
        assert skipped_entry["skipped"] is True


class TestCompleteRoutineRun:
    """Tests for complete_routine_run."""

    @patch("gateway.store.routine_runs.upsert_memory")
    @patch("gateway.store.routine_runs.get_connection")
    def test_complete_returns_result(self, mock_conn_fn, mock_upsert):
        now = datetime.now(timezone.utc)
        cur = MagicMock()
        cur.fetchone.return_value = (5, "bedtime", now, 4, 4)
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = complete_routine_run(run_id=101, user_id=1, rating=5, notes="Great!")

        assert result["status"] == "completed"
        assert result["rating"] == 5
        assert result["run_id"] == 101


class TestGetRoutineStats:
    """Tests for get_routine_stats."""

    @patch("gateway.store.routine_runs.get_connection")
    def test_stats_returns_structure(self, mock_conn_fn):
        cur = MagicMock()
        # First fetchone for aggregate stats
        cur.fetchone.return_value = (10, 8, 2, 12.5, 4.2)
        # Second fetchall for streak dates
        cur.fetchall.return_value = []
        ctx = MagicMock()
        ctx.__enter__ = MagicMock(return_value=cur)
        ctx.__exit__ = MagicMock(return_value=False)
        mock_conn_fn.return_value.__enter__.return_value.cursor.return_value = ctx

        result = get_routine_stats(user_id=1, days=30)

        assert result["total_runs"] == 10
        assert result["completed_runs"] == 8
        assert result["abandoned_runs"] == 2
        assert result["completion_rate"] == 80.0
        assert result["avg_duration_minutes"] == 12.5
        assert result["days_analyzed"] == 30

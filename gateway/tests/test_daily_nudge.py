"""Tests for daily nudge job (M7.4).

Tests the quiet-hours logic, user eligibility, and graceful handling
of empty user lists.
"""
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime

from gateway.jobs.daily_nudge import _is_quiet_hours, _get_eligible_users, run_daily_nudge


def _patch_utcnow(year, month, day, hour, minute, second=0):
    """Return a context manager that patches datetime.utcnow in the datetime module.

    _is_quiet_hours does ``from datetime import datetime`` locally, so we
    patch the class-level utcnow on ``datetime.datetime`` in the stdlib
    module itself.
    """
    fake_now = datetime(year, month, day, hour, minute, second)
    return patch("datetime.datetime", wraps=datetime, **{"utcnow.return_value": fake_now})


# ============================================================================
# _is_quiet_hours tests
# ============================================================================
class TestIsQuietHours:
    """Test quiet-hours boundary logic.

    _is_quiet_hours does `from datetime import datetime, time` locally,
    so we patch datetime.datetime.utcnow to control the clock.
    """

    def _make_profile(self, quiet_start="21:30", quiet_end="07:00"):
        return {
            "preferences": {"notifications": {"quiet_start": quiet_start, "quiet_end": quiet_end}}
        }

    def test_quiet_during_late_night(self):
        """22:00 should be quiet (default quiet hours 21:30-07:00)."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 22, 0), \
             patch("gateway.store.profile.get_or_create_profile", return_value=self._make_profile()):
            assert _is_quiet_hours(1, db) is True

    def test_not_quiet_during_afternoon(self):
        """14:00 should NOT be quiet."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 14, 0), \
             patch("gateway.store.profile.get_or_create_profile", return_value=self._make_profile()):
            assert _is_quiet_hours(1, db) is False

    def test_quiet_at_boundary_start(self):
        """21:30 exactly is the start of quiet — should be quiet."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 21, 30), \
             patch("gateway.store.profile.get_or_create_profile", return_value=self._make_profile()):
            assert _is_quiet_hours(1, db) is True

    def test_quiet_at_early_morning(self):
        """05:00 should be quiet (within 21:30-07:00 overnight window)."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 5, 0), \
             patch("gateway.store.profile.get_or_create_profile", return_value=self._make_profile()):
            assert _is_quiet_hours(1, db) is True

    def test_not_quiet_just_after_end(self):
        """07:01 should NOT be quiet (quiet ends at 07:00)."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 7, 1), \
             patch("gateway.store.profile.get_or_create_profile", return_value=self._make_profile()):
            assert _is_quiet_hours(1, db) is False

    def test_profile_missing_uses_defaults(self):
        """If profile lookup fails, should fall back to defaults and not crash."""
        db = MagicMock()
        with _patch_utcnow(2026, 4, 5, 22, 0), \
             patch("gateway.store.profile.get_or_create_profile", side_effect=Exception("DB error")):
            # 22:00 is within default quiet hours (21:30-07:00)
            assert _is_quiet_hours(1, db) is True


# ============================================================================
# _get_eligible_users tests
# ============================================================================
class TestGetEligibleUsers:
    """Test user eligibility query."""

    def test_returns_empty_when_no_device_tokens(self):
        """No users with device tokens means empty list."""
        db = MagicMock()
        db.execute.return_value.fetchall.return_value = []

        result = _get_eligible_users(db)
        assert result == []

    def test_returns_user_dicts(self):
        """Should return list of dicts with user_id."""
        db = MagicMock()
        mock_row = MagicMock()
        mock_row.user_id = 42
        db.execute.return_value.fetchall.return_value = [mock_row]

        result = _get_eligible_users(db)
        assert len(result) == 1
        assert result[0]["user_id"] == 42

    def test_db_error_returns_empty(self):
        """Database error should return empty list, not crash."""
        db = MagicMock()
        db.execute.side_effect = Exception("Connection refused")

        result = _get_eligible_users(db)
        assert result == []


# ============================================================================
# run_daily_nudge tests
# ============================================================================
class TestRunDailyNudge:
    """Test the main daily nudge orchestrator."""

    @pytest.mark.asyncio
    async def test_empty_user_list_no_crash(self):
        """run_daily_nudge should complete gracefully with no eligible users."""
        db = MagicMock()

        with patch("gateway.jobs.daily_nudge._get_eligible_users", return_value=[]):
            result = await run_daily_nudge(db)

        assert result["sent"] == 0
        assert result["skipped"] == 0

    @pytest.mark.asyncio
    async def test_quiet_hours_skips_user(self):
        """Users in quiet hours should be skipped, not sent notifications."""
        db = MagicMock()

        with patch("gateway.jobs.daily_nudge._get_eligible_users", return_value=[{"user_id": 1}]), \
             patch("gateway.jobs.daily_nudge._is_quiet_hours", return_value=True):
            result = await run_daily_nudge(db)

        assert result["sent"] == 0
        assert result["skipped"] == 1

    @pytest.mark.asyncio
    async def test_evaluation_error_does_not_crash(self):
        """If scheduler.evaluate_user raises, loop continues to next user."""
        db = MagicMock()

        mock_scheduler = MagicMock()
        mock_scheduler.evaluate_user.side_effect = Exception("Scheduler error")

        with patch("gateway.jobs.daily_nudge._get_eligible_users", return_value=[
            {"user_id": 1}, {"user_id": 2}
        ]), \
             patch("gateway.jobs.daily_nudge._is_quiet_hours", return_value=False), \
             patch("gateway.jobs.daily_nudge.SmartScheduler", return_value=mock_scheduler):
            result = await run_daily_nudge(db)

        # Both users had evaluation errors but job completed
        assert result["sent"] == 0

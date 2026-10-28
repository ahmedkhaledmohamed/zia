"""Tests for SmartScheduler (M7.4).

Tests the context-aware notification evaluation logic.
"""
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

from gateway.services.smart_scheduler import SmartScheduler, MAX_DAILY, MAX_WEEKLY


@pytest.fixture
def scheduler():
    return SmartScheduler()


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def sample_profile():
    return {
        "household": {
            "kids": [
                {"name": "Emma", "age_years": 4},
                {"name": "Jake", "age_years": 7},
            ]
        },
        "preferences": {
            "schedule": {"preferred_bedtime": "19:30"},
            "notifications": {"quiet_start": "21:30", "quiet_end": "07:00"},
        },
    }


class TestSmartSchedulerLimits:
    """Test daily/weekly notification caps."""

    def test_respects_daily_limit(self, scheduler, mock_db):
        """No notifications when daily limit reached."""
        with patch.object(scheduler, "_count_sent", return_value=MAX_DAILY):
            result = scheduler.evaluate_user(1, mock_db)
            assert result == []

    def test_respects_weekly_limit(self, scheduler, mock_db):
        """No notifications when weekly limit reached."""
        with patch.object(scheduler, "_count_sent", side_effect=[0, MAX_WEEKLY]):
            result = scheduler.evaluate_user(1, mock_db)
            assert result == []

    def test_returns_max_remaining_slots(self, scheduler, mock_db, sample_profile):
        """Returns at most (MAX_DAILY - sent_today) candidates."""
        with patch.object(scheduler, "_count_sent", return_value=1), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", return_value=None), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=datetime.utcnow()):
            result = scheduler.evaluate_user(1, mock_db)
            # With 1 sent today, max 1 more
            assert len(result) <= MAX_DAILY - 1


class TestSmartSchedulerRules:
    """Test individual notification rules."""

    def test_stale_meal_plan_triggers_nudge(self, scheduler, mock_db, sample_profile):
        """No meal plan for 7+ days triggers meal planning nudge."""
        old_date = datetime.utcnow() - timedelta(days=8)
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", side_effect=lambda uid, db, t: old_date if t == "meal_plan" else None), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=datetime.utcnow()):
            result = scheduler.evaluate_user(1, mock_db)
            types = [c["type"] for c in result]
            assert "meal_planning_nudge" in types

    def test_no_meal_plan_at_all_triggers_nudge(self, scheduler, mock_db, sample_profile):
        """Never having a meal plan triggers nudge."""
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", return_value=None), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=datetime.utcnow()):
            result = scheduler.evaluate_user(1, mock_db)
            types = [c["type"] for c in result]
            assert "meal_planning_nudge" in types

    def test_recent_meal_plan_no_nudge(self, scheduler, mock_db, sample_profile):
        """Recent meal plan (< 7 days) should NOT trigger nudge."""
        recent_date = datetime.utcnow() - timedelta(days=2)
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", return_value=recent_date), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=datetime.utcnow()):
            result = scheduler.evaluate_user(1, mock_db)
            types = [c["type"] for c in result]
            assert "meal_planning_nudge" not in types

    def test_inactive_user_gets_re_engagement(self, scheduler, mock_db, sample_profile):
        """User inactive for 3+ days gets re-engagement nudge."""
        old_interaction = datetime.utcnow() - timedelta(days=4)
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", return_value=datetime.utcnow()), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=old_interaction):
            result = scheduler.evaluate_user(1, mock_db)
            types = [c["type"] for c in result]
            assert "re_engagement" in types

    def test_no_profile_returns_empty(self, scheduler, mock_db):
        """Missing profile returns no candidates."""
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=None):
            result = scheduler.evaluate_user(1, mock_db)
            assert result == []

    def test_candidates_sorted_by_priority(self, scheduler, mock_db, sample_profile):
        """Candidates are returned highest priority first."""
        with patch.object(scheduler, "_count_sent", return_value=0), \
             patch.object(scheduler, "_get_profile", return_value=sample_profile), \
             patch.object(scheduler, "_latest_artifact", return_value=None), \
             patch.object(scheduler, "_active_grocery_session", return_value=None), \
             patch.object(scheduler, "_last_interaction", return_value=datetime.utcnow() - timedelta(days=5)):
            result = scheduler.evaluate_user(1, mock_db)
            if len(result) >= 2:
                assert result[0]["priority"] >= result[1]["priority"]


class TestSmartSchedulerHelpers:
    """Test helper methods."""

    def test_get_kid_names(self, scheduler):
        profile = {"household": {"kids": [{"name": "Emma"}, {"name": "Jake"}]}}
        assert scheduler._get_kid_names(profile) == ["Emma", "Jake"]

    def test_get_kid_names_empty(self, scheduler):
        assert scheduler._get_kid_names({}) == []

    def test_get_bedtime_hour(self, scheduler):
        profile = {"preferences": {"schedule": {"preferred_bedtime": "19:30"}}}
        assert scheduler._get_bedtime_hour(profile) == 19

    def test_get_bedtime_hour_missing(self, scheduler):
        assert scheduler._get_bedtime_hour({}) is None

    def test_optimal_send_hour_defaults(self, scheduler, mock_db):
        """Falls back to defaults when no usage data."""
        mock_db.execute.return_value.fetchone.return_value = None
        hour = scheduler.get_optimal_send_hour(1, mock_db, "meal_planning_nudge")
        assert hour == 16  # Default for meal planning

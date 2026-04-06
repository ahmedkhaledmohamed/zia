"""
Tests for WeeklyReviewAgent.

Validates weekly summary generation, empty-week handling,
stats inclusion, and response structure.
"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

from gateway.agents.weekly_review_agent import WeeklyReviewAgent, WeeklyStats


def _make_routed_result(text="Great week! Here's your summary."):
    return {
        "text": text,
        "usage": {"input_tokens": 150, "output_tokens": 200, "total_tokens": 350},
        "cost_usd": 0.003,
        "meta": {"routed_model": "gpt-4o-mini", "cache_hit": False},
    }


def _make_empty_stats():
    now = datetime.now()
    week_start = now - timedelta(days=now.weekday() + 7)
    week_end = week_start + timedelta(days=7)
    return WeeklyStats(
        routines_completed=0,
        routines_total=0,
        avg_bedtime=None,
        streak_days=0,
        meals_planned=0,
        meals_this_week=[],
        grocery_trips=0,
        chores_completed=0,
        chores_total=0,
        week_start=week_start,
        week_end=week_end,
    )


def _make_populated_stats():
    now = datetime.now()
    week_start = now - timedelta(days=now.weekday() + 7)
    week_end = week_start + timedelta(days=7)
    return WeeklyStats(
        routines_completed=5,
        routines_total=7,
        avg_bedtime="19:45",
        streak_days=5,
        meals_planned=3,
        meals_this_week=["Pasta night", "Taco Tuesday", "Stir-fry Wednesday"],
        grocery_trips=2,
        chores_completed=4,
        chores_total=6,
        week_start=week_start,
        week_end=week_end,
    )


SAMPLE_PROFILE = {
    "household": {
        "kids": [{"name": "Emma"}, {"name": "Jake"}],
    },
}


@pytest.mark.asyncio
async def test_generates_weekly_summary():
    """Agent returns a text summary for a populated week."""
    agent = WeeklyReviewAgent()

    with patch.object(agent, "_gather_week_stats", return_value=_make_populated_stats()), \
         patch("gateway.agents.weekly_review_agent.run_synthesis_routed", return_value=_make_routed_result(
             "What an amazing week! You completed 5 out of 7 bedtime routines."
         )):

        result = await agent.run(
            user_id=1,
            prompt="",
            profile=SAMPLE_PROFILE,
            context={},
            db=None,
        )

    assert "text" in result
    assert len(result["text"]) > 0
    assert "amazing" in result["text"].lower()


@pytest.mark.asyncio
async def test_handles_no_data_for_the_week():
    """Agent returns a meaningful response even when the week had no activity."""
    agent = WeeklyReviewAgent()

    with patch.object(agent, "_gather_week_stats", return_value=_make_empty_stats()), \
         patch("gateway.agents.weekly_review_agent.run_synthesis_routed", return_value=_make_routed_result(
             "This week was a quiet one. Let's make next week count!"
         )):

        result = await agent.run(
            user_id=1,
            prompt="",
            profile=SAMPLE_PROFILE,
            context={},
            db=None,
        )

    assert "text" in result
    stats = result["meta"]["stats"]
    assert stats["routines_completed"] == 0
    assert stats["meals_planned"] == 0
    assert stats["chores_completed"] == 0


@pytest.mark.asyncio
async def test_stats_include_routine_meal_chore_counts():
    """Meta stats must include counts for routines, meals, and chores."""
    agent = WeeklyReviewAgent()
    populated = _make_populated_stats()

    with patch.object(agent, "_gather_week_stats", return_value=populated), \
         patch("gateway.agents.weekly_review_agent.run_synthesis_routed", return_value=_make_routed_result()):

        result = await agent.run(
            user_id=1,
            prompt="",
            profile=SAMPLE_PROFILE,
            context={},
            db=None,
        )

    stats = result["meta"]["stats"]
    assert stats["routines_completed"] == 5
    assert stats["routines_total"] == 7
    assert stats["meals_planned"] == 3
    assert stats["chores_completed"] == 4
    assert stats["chores_total"] == 6
    assert stats["streak_days"] == 5
    assert stats["avg_bedtime"] == "19:45"
    assert stats["grocery_trips"] == 2


@pytest.mark.asyncio
async def test_response_structure_validation():
    """Response must have text, usage, cost_usd, and meta with stats and week dates."""
    agent = WeeklyReviewAgent()

    with patch.object(agent, "_gather_week_stats", return_value=_make_populated_stats()), \
         patch("gateway.agents.weekly_review_agent.run_synthesis_routed", return_value=_make_routed_result()):

        result = await agent.run(
            user_id=1,
            prompt="",
            profile=SAMPLE_PROFILE,
            context={},
            db=None,
        )

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert isinstance(result["cost_usd"], (int, float))

    meta = result["meta"]
    assert "stats" in meta
    assert "week_start" in meta
    assert "week_end" in meta
    # week_start and week_end should be ISO format strings
    datetime.fromisoformat(meta["week_start"])
    datetime.fromisoformat(meta["week_end"])

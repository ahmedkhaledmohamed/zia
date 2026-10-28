"""
Tests for DailyBriefingAgent.

Validates briefing generation, empty-artifact handling,
time-of-day awareness, and response structure.
"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime

from gateway.agents.briefing_agent import DailyBriefingAgent


def _make_routed_result(text="Good morning! Here's your day ahead."):
    return {
        "text": text,
        "usage": {"input_tokens": 60, "output_tokens": 80, "total_tokens": 140},
        "cost_usd": 0.001,
        "meta": {"routed_model": "gpt-4o-mini", "cache_hit": False},
    }


SAMPLE_PROFILE = {
    "household": {
        "kids": [{"name": "Emma", "age_years": 4}],
    },
    "schedule": {"bedtime": {"weekday": "19:30", "weekend": "20:30"}},
    "preferences": {},
}


@pytest.mark.asyncio
async def test_generates_daily_briefing_text():
    """Agent returns a non-empty text briefing."""
    agent = DailyBriefingAgent()

    with patch.object(agent, "_gather_briefing_data", return_value={
        "meals": {"title": "Pasta night", "plan_text": "Spaghetti with meatballs", "created_at": "2026-04-05"},
        "kids": [{"name": "Emma", "age": 4}],
    }), \
         patch("gateway.agents.briefing_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.briefing_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="morning",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert len(result["text"]) > 0


@pytest.mark.asyncio
async def test_handles_no_artifacts_empty_day():
    """Agent does not crash when there are no saved artifacts."""
    agent = DailyBriefingAgent()

    with patch.object(agent, "_gather_briefing_data", return_value={}), \
         patch("gateway.agents.briefing_agent.run_synthesis_routed", return_value=_make_routed_result(
             "Looks like a fresh start! No plans saved yet."
         )), \
         patch("gateway.agents.briefing_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="morning",
            profile={"household": {}, "schedule": {}},
            context={},
        )

    assert "text" in result
    meta = result["meta"]
    assert meta["has_meal_plan"] is False
    assert meta["has_routine"] is False
    assert meta["has_chores"] is False


@pytest.mark.asyncio
async def test_time_of_day_awareness_morning():
    """Prompt 'morning' produces a morning briefing_type."""
    agent = DailyBriefingAgent()

    with patch.object(agent, "_gather_briefing_data", return_value={}), \
         patch("gateway.agents.briefing_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.briefing_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="morning",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert result["meta"]["briefing_type"] == "morning"


@pytest.mark.asyncio
async def test_time_of_day_awareness_evening():
    """Prompt 'evening' produces an evening briefing_type."""
    agent = DailyBriefingAgent()

    with patch.object(agent, "_gather_briefing_data", return_value={}), \
         patch("gateway.agents.briefing_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.briefing_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="evening",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert result["meta"]["briefing_type"] == "evening"


@pytest.mark.asyncio
async def test_response_structure_has_required_fields():
    """Response must have text, usage, cost_usd, and meta with briefing metadata."""
    agent = DailyBriefingAgent()

    with patch.object(agent, "_gather_briefing_data", return_value={
        "meals": {"title": "Tacos", "plan_text": "Taco Tuesday", "created_at": "2026-04-05"},
    }), \
         patch("gateway.agents.briefing_agent.run_synthesis_routed", return_value=_make_routed_result()), \
         patch("gateway.agents.briefing_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="morning",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert isinstance(result["cost_usd"], float)

    meta = result["meta"]
    assert "briefing_type" in meta
    assert "has_meal_plan" in meta
    assert "has_routine" in meta
    assert "has_chores" in meta
    assert "sections" in meta

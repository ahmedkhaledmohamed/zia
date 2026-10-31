"""
Tests for RoutineAgent.

Validates routine planning workflow, step extraction, variety checking,
response structure, and graceful handling of empty/missing profiles.
"""
import pytest
import json
from unittest.mock import patch, AsyncMock, MagicMock
from gateway.agents.routine_agent import (
    RoutineAgent,
    _get_step_icon,
    _estimate_step_duration,
    _extract_steps_from_text,
    _estimate_total_duration,
)


MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "routine_type": "bedtime",
        "age_range": "3-5",
        "search_query": "bedtime routine toddler calming",
    }),
    "usage": {"input_tokens": 80, "output_tokens": 40, "total_tokens": 120},
    "cost_usd": 0.0004,
    "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
}

MOCK_SYNTHESIS_RESPONSE = {
    "text": json.dumps({"steps": [
        {"title": "Bath time", "description": "Give your child a warm bath.", "duration_minutes": 10},
        {"title": "Brush teeth", "description": "Brush gently together.", "duration_minutes": 3},
        {"title": "Pajamas", "description": "Change into pajamas.", "duration_minutes": 5},
        {"title": "Storytime", "description": "Read one calming book.", "duration_minutes": 10},
        {"title": "Cuddle", "description": "Share a quiet hug.", "duration_minutes": 5}],
        "tip": "Keep the sequence predictable."}),
    "usage": {"input_tokens": 250, "output_tokens": 180, "total_tokens": 430},
    "cost_usd": 0.0025,
    "model": "together/Qwen/Qwen3.5-9B",
}

SAMPLE_PROFILE = {
    "household": {
        "kids": [
            {"name": "Emma", "age_years": 4},
            {"name": "Jake", "age_years": 7},
        ],
        "children": [
            {"name": "Emma", "age": 4},
            {"name": "Jake", "age": 7},
        ],
    },
    "schedule": {
        "bedtime": {
            "weekday": "19:30",
            "weekend": "20:30",
            "wind_down_minutes": 30,
        },
    },
}


@pytest.mark.asyncio
async def test_routine_agent_generates_valid_response(sample_profile):
    """RoutineAgent returns text, usage, cost_usd, meta, steps, and total_duration."""
    agent = RoutineAgent()

    with patch("gateway.agents.routine_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.routine_agent.structured_chat", return_value=MOCK_SYNTHESIS_RESPONSE), \
         patch("gateway.agents.routine_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.routine_agent.list_artifacts", return_value=[]), \
         patch("gateway.agents.routine_agent.build_time_hints_for_routines", return_value=[]), \
         patch("gateway.agents.routine_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="Create a bedtime routine for my 4 year old",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert len(result["text"]) > 0
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result
    assert "steps" in result
    assert "total_duration_minutes" in result
    assert isinstance(result["steps"], list)
    assert result["text"].startswith("1. Bath time (10 min):")
    assert len(result["steps"]) == 5


@pytest.mark.asyncio
async def test_routine_agent_handles_empty_profile():
    """RoutineAgent does not crash with empty/missing profile fields."""
    agent = RoutineAgent()
    empty_profile = {}

    with patch("gateway.agents.routine_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.routine_agent.structured_chat", return_value=MOCK_SYNTHESIS_RESPONSE), \
         patch("gateway.agents.routine_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.routine_agent.list_artifacts", return_value=[]), \
         patch("gateway.agents.routine_agent.build_time_hints_for_routines", return_value=[]), \
         patch("gateway.agents.routine_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="Help with morning routine",
            profile=empty_profile,
            context={},
        )

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result


@pytest.mark.asyncio
async def test_routine_agent_response_includes_expected_metadata():
    """Response meta includes routine_type, age_range, model info, and cost aggregation."""
    agent = RoutineAgent()

    with patch("gateway.agents.routine_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.routine_agent.structured_chat", return_value=MOCK_SYNTHESIS_RESPONSE), \
         patch("gateway.agents.routine_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.routine_agent.list_artifacts", return_value=[]), \
         patch("gateway.agents.routine_agent.build_time_hints_for_routines", return_value=[]), \
         patch("gateway.agents.routine_agent.get_language_instruction", return_value=""):

        result = await agent.run(
            user_id=1,
            prompt="Bedtime routine",
            profile=SAMPLE_PROFILE,
            context={},
        )

    meta = result["meta"]
    assert meta["routine_type"] == "bedtime"
    assert meta["age_range"] == "3-5"
    assert "planning_model" in meta
    assert "synthesis_model" in meta
    assert "similarity_score" in meta
    assert "num_steps" in meta

    # Usage should aggregate planner + synthesis
    assert result["usage"]["input_tokens"] == 80 + 250
    assert result["usage"]["output_tokens"] == 40 + 180
    assert result["cost_usd"] == pytest.approx(0.0004 + 0.0025)


@pytest.mark.asyncio
async def test_routine_agent_rejects_bad_planning_without_inventing_age_or_routine():
    """Invalid planner output cannot become a successful fabricated plan."""
    agent = RoutineAgent()

    bad_planning = {
        "text": "Sure, I'll help with a bedtime routine!",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    with patch("gateway.agents.routine_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.routine_agent.structured_chat", return_value=MOCK_SYNTHESIS_RESPONSE), \
         patch("gateway.agents.routine_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.routine_agent.list_artifacts", return_value=[]), \
         patch("gateway.agents.routine_agent.build_time_hints_for_routines", return_value=[]), \
         patch("gateway.agents.routine_agent.get_language_instruction", return_value=""), \
         pytest.raises(ValueError, match="routine plan could not be validated"):
        await agent.run(user_id=1, prompt="Help with routine", profile={}, context={})



# ---- Unit tests for helper functions ----

def test_get_step_icon_bath():
    assert _get_step_icon("Bath time") == "drop.fill"


def test_get_step_icon_default():
    assert _get_step_icon("Unknown activity") == "circle.fill"


def test_estimate_step_duration_explicit():
    assert _estimate_step_duration("Read for 15 minutes") == 15


def test_estimate_step_duration_activity_default():
    assert _estimate_step_duration("Brush teeth") == 3


def test_extract_steps_from_numbered_text():
    text = (
        "1. Bath time: Warm bath for the kids\n"
        "2. Pajamas: Change into pajamas\n"
        "3. Story: Read a bedtime book\n"
    )
    steps = _extract_steps_from_text(text)
    assert len(steps) == 3
    assert steps[0]["title"] == "Bath time"
    assert steps[0]["order"] == 0
    assert "icon" in steps[0]
    assert "duration_minutes" in steps[0]


def test_estimate_total_duration():
    steps = [
        {"duration_minutes": 10},
        {"duration_minutes": 5},
        {"duration_minutes": 3},
    ]
    assert _estimate_total_duration(steps) == 18


@pytest.mark.asyncio
async def test_all_routine_variety_attempts_are_included_in_reported_usage_and_cost():
    with patch("gateway.agents.routine_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.routine_agent.structured_chat", return_value=MOCK_SYNTHESIS_RESPONSE) as generate, \
         patch("gateway.agents.routine_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.routine_agent.list_artifacts", return_value=[
             {"title": "Previous routine", "payload": {"plan_text": "Previous steps"}}]), \
         patch.object(RoutineAgent, "_check_similarity_with_recent", new_callable=AsyncMock, side_effect=[1.0, 0.0]):
        result = await RoutineAgent().run(1, "Create a different bedtime routine", SAMPLE_PROFILE, {})
    assert generate.call_count == 2
    assert result["usage"]["total_tokens"] == 120 + 2 * 430
    assert result["cost_usd"] == pytest.approx(.0004 + 2 * .0025)
    assert result["meta"]["num_variety_attempts"] == 2

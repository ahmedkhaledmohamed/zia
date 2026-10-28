"""
Tests for SchoolAgent (M5.5.2).

Validates lunch planning, allergy safety, request type routing, and fallback defaults.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.school_agent import SchoolAgent


MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "request_type": "lunch_plan",
        "child_ages": [6],
        "school_days": 5,
        "dietary_restrictions": ["nut-free"],
        "prep_time_budget_minutes": 15,
        "week_structure": [
            {"day": "Monday", "main": "Turkey wrap", "side": "Apple slices", "snack": "Yogurt"},
            {"day": "Tuesday", "main": "Pasta salad", "side": "Carrot sticks", "snack": "Cheese"},
        ],
    }),
    "usage": {"input_tokens": 90, "output_tokens": 60, "total_tokens": 150},
    "cost_usd": 0.0006,
    "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
}

MOCK_SYNTHESIS_RESPONSE = {
    "text": "Here is your weekly lunch box plan...",
    "usage": {"input_tokens": 250, "output_tokens": 180, "total_tokens": 430},
    "cost_usd": 0.003,
    "meta": {"routed_model": "openai/gpt-4o", "cache_hit": False},
}


@pytest.mark.asyncio
async def test_school_agent_returns_valid_response():
    """SchoolAgent should return text, usage, cost_usd, and meta."""
    agent = SchoolAgent()

    profile = {
        "household": {"children": [{"age": 6, "name": "Emma"}]},
        "preferences": {},
    }

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Plan school lunches for the week", profile=profile, context={})

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result


@pytest.mark.asyncio
async def test_school_agent_artifact_structure():
    """Artifact should be lunch_plan with expected payload keys."""
    agent = SchoolAgent()

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Lunch ideas", profile={}, context={})

    artifact = result["meta"]["artifact"]
    assert artifact["type"] == "lunch_plan"

    payload = artifact["payload"]
    assert "plan_text" in payload
    assert payload["request_type"] == "lunch_plan"
    assert "lunches" in payload
    assert len(payload["lunches"]) == 2  # Monday and Tuesday from mock


@pytest.mark.asyncio
async def test_school_agent_allergy_safety():
    """Allergy information from children's profiles should appear in synthesis prompt."""
    agent = SchoolAgent()

    profile = {
        "household": {
            "children": [
                {"age": 6, "name": "Emma", "dietary_restrictions": ["peanuts", "tree nuts"]},
                {"age": 9, "name": "Jake", "dietary_restrictions": ["dairy"]},
            ]
        },
        "preferences": {},
    }

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_synth:
        result = await agent.run(user_id=1, prompt="Plan school lunches", profile=profile, context={})

    # Verify allergy note was passed to synthesis
    synth_args = mock_synth.call_args
    user_prompt = synth_args[1]["user_prompt"]
    assert "CRITICAL ALLERGY SAFETY" in user_prompt
    assert "peanuts" in user_prompt
    assert "dairy" in user_prompt

    # Meta should indicate allergies present
    assert result["meta"]["has_allergies"] is True


@pytest.mark.asyncio
async def test_school_agent_no_allergies():
    """When no allergies, has_allergies should be False."""
    agent = SchoolAgent()

    profile = {
        "household": {"children": [{"age": 7}]},
        "preferences": {},
    }

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Lunch ideas", profile=profile, context={})

    assert result["meta"]["has_allergies"] is False


@pytest.mark.asyncio
async def test_school_agent_fallback_on_bad_json():
    """When planner returns invalid JSON, agent should use defaults."""
    agent = SchoolAgent()

    bad_planning = {
        "text": "I can help with lunches!",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="School lunches", profile={}, context={})

    meta = result["meta"]
    assert meta["request_type"] == "lunch_plan"
    assert meta["school_days"] == 5
    assert meta["prep_time_minutes"] == 15


@pytest.mark.asyncio
async def test_school_agent_build_synthesis_system():
    """_build_synthesis_system should return different prompts per request type."""
    for req_type in ["lunch_plan", "supply_list", "teacher_email", "field_trip_prep", "unknown"]:
        system = SchoolAgent._build_synthesis_system(req_type, "")
        assert isinstance(system, str)
        assert len(system) > 50


@pytest.mark.asyncio
async def test_school_agent_usage_aggregation():
    """Usage tokens and cost should sum planning + synthesis."""
    agent = SchoolAgent()

    with patch("gateway.agents.school_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.school_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Lunch plan", profile={}, context={})

    assert result["usage"]["input_tokens"] == 90 + 250
    assert result["usage"]["output_tokens"] == 60 + 180
    assert result["cost_usd"] == pytest.approx(0.0006 + 0.003)

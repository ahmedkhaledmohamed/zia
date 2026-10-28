"""
Tests for ActivityAgent (M5.5.1).

Validates two-phase workflow, artifact structure, and fallback on bad JSON.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.activity_agent import ActivityAgent


MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "activity_type": "creative",
        "setting": "indoor",
        "duration_minutes": 30,
        "age_range": "3-7",
        "num_activities": 4,
        "theme": "space",
    }),
    "usage": {"input_tokens": 80, "output_tokens": 40, "total_tokens": 120},
    "cost_usd": 0.0005,
    "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
}

MOCK_SYNTHESIS_RESPONSE = {
    "text": "Here are 4 space-themed creative activities for your kids...",
    "usage": {"input_tokens": 200, "output_tokens": 150, "total_tokens": 350},
    "cost_usd": 0.002,
    "meta": {"routed_model": "openai/gpt-4o", "cache_hit": False},
}


@pytest.mark.asyncio
async def test_activity_agent_returns_valid_response():
    """ActivityAgent should return text, usage, cost_usd, and meta."""
    agent = ActivityAgent()

    profile = {
        "household": {"children": [{"age": 5, "name": "Emma"}]},
        "preferences": {"interests": ["arts"]},
    }

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Indoor activities for a rainy day", profile=profile, context={})

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result
    assert result["text"] == MOCK_SYNTHESIS_RESPONSE["text"]


@pytest.mark.asyncio
async def test_activity_agent_usage_aggregation():
    """Usage tokens and cost should sum planning + synthesis."""
    agent = ActivityAgent()

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Fun activities", profile={}, context={})

    assert result["usage"]["input_tokens"] == 80 + 200
    assert result["usage"]["output_tokens"] == 40 + 150
    assert result["usage"]["total_tokens"] == 120 + 350
    assert result["cost_usd"] == pytest.approx(0.0005 + 0.002)


@pytest.mark.asyncio
async def test_activity_agent_artifact_structure():
    """Artifact should be activity_plan with expected payload keys."""
    agent = ActivityAgent()

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Craft ideas", profile={}, context={})

    artifact = result["meta"]["artifact"]
    assert artifact["type"] == "activity_plan"

    payload = artifact["payload"]
    assert "plan_text" in payload
    assert payload["activity_type"] == "creative"
    assert payload["setting"] == "indoor"
    assert payload["age_range"] == "3-7"


@pytest.mark.asyncio
async def test_activity_agent_meta_fields():
    """Meta should contain activity details and model info."""
    agent = ActivityAgent()

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Outdoor games", profile={}, context={})

    meta = result["meta"]
    assert meta["activity_type"] == "creative"
    assert meta["setting"] == "indoor"
    assert meta["duration_minutes"] == 30
    assert meta["age_range"] == "3-7"
    assert meta["planning_model"] == "openai/gpt-4o-mini"
    assert meta["synthesis_model"] == "openai/gpt-4o"


@pytest.mark.asyncio
async def test_activity_agent_fallback_on_bad_json():
    """When planner returns invalid JSON, agent should use defaults."""
    agent = ActivityAgent()

    bad_planning = {
        "text": "not valid json",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Things to do", profile={}, context={})

    # Should fall back to defaults
    meta = result["meta"]
    assert meta["activity_type"] == "creative"
    assert meta["setting"] == "either"
    assert meta["duration_minutes"] == 30
    assert meta["age_range"] == "3-10"


@pytest.mark.asyncio
async def test_activity_agent_feedback_instructions():
    """Feedback instructions from context should be included in synthesis."""
    agent = ActivityAgent()

    context = {"feedback_instructions": "More outdoor options please"}

    with patch("gateway.agents.activity_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE) as mock_plan, \
         patch("gateway.agents.activity_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_synth:
        await agent.run(user_id=1, prompt="Activities", profile={}, context=context)

    # Verify feedback was included in synthesis prompt
    synth_call_args = mock_synth.call_args
    assert "More outdoor options" in synth_call_args[1]["user_prompt"]

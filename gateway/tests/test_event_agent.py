"""
Tests for EventAgent (M5.5.4).

Validates event planning workflow, allergy handling for menus,
artifact structure, and fallback defaults.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.event_agent import EventAgent


MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "event_type": "birthday_party",
        "child_name": "Emma",
        "child_age": 5,
        "guest_count": 12,
        "budget_level": "medium",
        "theme": "dinosaurs",
        "duration_hours": 3,
        "venue": "home",
        "dietary_restrictions": [],
        "timeline_sections": ["2_weeks_before", "1_week_before", "day_of"],
    }),
    "usage": {"input_tokens": 100, "output_tokens": 70, "total_tokens": 170},
    "cost_usd": 0.0007,
    "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
}

MOCK_SYNTHESIS_RESPONSE = {
    "text": "Here is your dinosaur-themed birthday party plan for Emma...",
    "usage": {"input_tokens": 300, "output_tokens": 250, "total_tokens": 550},
    "cost_usd": 0.004,
    "meta": {"routed_model": "openai/gpt-4o", "cache_hit": False},
}


@pytest.mark.asyncio
async def test_event_agent_returns_valid_response():
    """EventAgent should return text, usage, cost_usd, and meta."""
    agent = EventAgent()

    profile = {
        "household": {"children": [{"age": 5, "name": "Emma"}]},
        "preferences": {},
    }

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Plan Emma's 5th birthday party", profile=profile, context={})

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result
    assert result["text"] == MOCK_SYNTHESIS_RESPONSE["text"]


@pytest.mark.asyncio
async def test_event_agent_artifact_structure():
    """Artifact should be event_plan with expected payload keys."""
    agent = EventAgent()

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Birthday party", profile={}, context={})

    artifact = result["meta"]["artifact"]
    assert artifact["type"] == "event_plan"

    payload = artifact["payload"]
    assert "plan_text" in payload
    assert payload["event_type"] == "birthday_party"
    assert payload["theme"] == "dinosaurs"
    assert payload["guest_count"] == 12
    assert "timeline" in payload
    assert len(payload["timeline"]) == 3


@pytest.mark.asyncio
async def test_event_agent_meta_fields():
    """Meta should contain event details and model info."""
    agent = EventAgent()

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Party planning", profile={}, context={})

    meta = result["meta"]
    assert meta["event_type"] == "birthday_party"
    assert meta["theme"] == "dinosaurs"
    assert meta["guest_count"] == 12
    assert meta["budget_level"] == "medium"
    assert meta["venue"] == "home"
    assert meta["duration_hours"] == 3
    assert meta["planning_model"] == "openai/gpt-4o-mini"
    assert meta["synthesis_model"] == "openai/gpt-4o"


@pytest.mark.asyncio
async def test_event_agent_allergy_in_synthesis():
    """Allergy information should be passed to synthesis prompt for menu safety."""
    agent = EventAgent()

    profile = {
        "household": {
            "children": [
                {"age": 5, "name": "Emma", "dietary_restrictions": ["peanuts", "gluten"]},
            ]
        },
        "preferences": {},
    }

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_synth:
        await agent.run(user_id=1, prompt="Birthday party", profile=profile, context={})

    synth_args = mock_synth.call_args
    user_prompt = synth_args[1]["user_prompt"]
    assert "DIETARY RESTRICTIONS" in user_prompt
    assert "peanuts" in user_prompt
    assert "gluten" in user_prompt


@pytest.mark.asyncio
async def test_event_agent_fallback_on_bad_json():
    """When planner returns invalid JSON, agent should use defaults."""
    agent = EventAgent()

    bad_planning = {
        "text": "Great party idea!",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    profile = {
        "household": {"children": [{"age": 7, "name": "Jake"}]},
    }

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Plan a party", profile=profile, context={})

    meta = result["meta"]
    assert meta["event_type"] == "birthday_party"
    assert meta["guest_count"] == 10
    assert meta["budget_level"] == "medium"
    assert meta["duration_hours"] == 3
    assert meta["venue"] == "home"


@pytest.mark.asyncio
async def test_event_agent_usage_aggregation():
    """Usage tokens and cost should sum planning + synthesis."""
    agent = EventAgent()

    with patch("gateway.agents.event_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.event_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Party", profile={}, context={})

    assert result["usage"]["input_tokens"] == 100 + 300
    assert result["usage"]["output_tokens"] == 70 + 250
    assert result["cost_usd"] == pytest.approx(0.0007 + 0.004)


@pytest.mark.asyncio
async def test_event_agent_build_synthesis_system():
    """_build_synthesis_system should return different prompts per event type."""
    for event_type in ["birthday_party", "playdate", "holiday", "family_gathering"]:
        system = EventAgent._build_synthesis_system(event_type, "")
        assert isinstance(system, str)
        assert len(system) > 50

    # Playdate should mention playdate-specific content
    playdate_system = EventAgent._build_synthesis_system("playdate", "")
    assert "playdate" in playdate_system.lower()

    # Holiday should mention traditions
    holiday_system = EventAgent._build_synthesis_system("holiday", "")
    assert "tradition" in holiday_system.lower()

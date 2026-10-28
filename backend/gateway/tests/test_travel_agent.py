"""
Tests for TravelAgent (M5.5.5).

Validates travel planning workflow, allergy/health notes in packing lists,
artifact structure, trip type routing, and fallback defaults.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.travel_agent import TravelAgent


MOCK_PLANNING_RESPONSE = {
    "text": json.dumps({
        "trip_type": "flight",
        "duration_days": 5,
        "child_ages": [2, 6],
        "destination_type": "domestic",
        "climate": "warm",
        "accommodation": "hotel",
        "packing_categories": ["essentials", "clothing", "entertainment", "food", "safety"],
    }),
    "usage": {"input_tokens": 85, "output_tokens": 50, "total_tokens": 135},
    "cost_usd": 0.0005,
    "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
}

MOCK_SYNTHESIS_RESPONSE = {
    "text": "Here is your family travel plan for a 5-day beach trip...",
    "usage": {"input_tokens": 280, "output_tokens": 220, "total_tokens": 500},
    "cost_usd": 0.0035,
    "meta": {"routed_model": "openai/gpt-4o", "cache_hit": False},
}


@pytest.mark.asyncio
async def test_travel_agent_returns_valid_response():
    """TravelAgent should return text, usage, cost_usd, and meta."""
    agent = TravelAgent()

    profile = {
        "household": {"children": [{"age": 2}, {"age": 6}]},
        "preferences": {},
    }

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Help me plan a beach vacation with the kids", profile=profile, context={})

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result
    assert result["text"] == MOCK_SYNTHESIS_RESPONSE["text"]


@pytest.mark.asyncio
async def test_travel_agent_artifact_structure():
    """Artifact should be travel_plan with expected payload keys."""
    agent = TravelAgent()

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Pack for trip", profile={}, context={})

    artifact = result["meta"]["artifact"]
    assert artifact["type"] == "travel_plan"

    payload = artifact["payload"]
    assert "plan_text" in payload
    assert payload["trip_type"] == "flight"
    assert payload["duration_days"] == 5
    assert "packing_categories" in payload
    assert "essentials" in payload["packing_categories"]


@pytest.mark.asyncio
async def test_travel_agent_meta_fields():
    """Meta should contain travel details and model info."""
    agent = TravelAgent()

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Family trip", profile={}, context={})

    meta = result["meta"]
    assert meta["trip_type"] == "flight"
    assert meta["duration_days"] == 5
    assert meta["destination_type"] == "domestic"
    assert meta["climate"] == "warm"
    assert meta["accommodation"] == "hotel"
    assert meta["planning_model"] == "openai/gpt-4o-mini"
    assert meta["synthesis_model"] == "openai/gpt-4o"


@pytest.mark.asyncio
async def test_travel_agent_allergy_health_note():
    """Allergy info should appear in synthesis prompt for safe packing/snacks."""
    agent = TravelAgent()

    profile = {
        "household": {
            "children": [
                {"age": 4, "dietary_restrictions": ["peanuts"]},
                {"age": 8, "dietary_restrictions": ["shellfish"]},
            ]
        },
        "preferences": {},
    }

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_synth:
        await agent.run(user_id=1, prompt="Pack for vacation", profile=profile, context={})

    synth_args = mock_synth.call_args
    user_prompt = synth_args[1]["user_prompt"]
    assert "DIETARY/HEALTH NOTE" in user_prompt
    assert "peanuts" in user_prompt
    assert "shellfish" in user_prompt


@pytest.mark.asyncio
async def test_travel_agent_no_allergies():
    """When no allergies, no dietary note in synthesis prompt."""
    agent = TravelAgent()

    profile = {
        "household": {"children": [{"age": 5}]},
    }

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_synth:
        await agent.run(user_id=1, prompt="Plan a trip", profile=profile, context={})

    synth_args = mock_synth.call_args
    user_prompt = synth_args[1]["user_prompt"]
    assert "DIETARY/HEALTH NOTE" not in user_prompt


@pytest.mark.asyncio
async def test_travel_agent_fallback_on_bad_json():
    """When planner returns invalid JSON, agent should use defaults."""
    agent = TravelAgent()

    bad_planning = {
        "text": "Sure, let me help with your trip!",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Help with trip", profile={}, context={})

    meta = result["meta"]
    assert meta["trip_type"] == "flight"
    assert meta["duration_days"] == 5
    assert meta["destination_type"] == "domestic"
    assert meta["climate"] == "mixed"
    assert meta["accommodation"] == "hotel"


@pytest.mark.asyncio
async def test_travel_agent_usage_aggregation():
    """Usage tokens and cost should sum planning + synthesis."""
    agent = TravelAgent()

    with patch("gateway.agents.travel_agent.run_planner_routed", return_value=MOCK_PLANNING_RESPONSE), \
         patch("gateway.agents.travel_agent.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Trip plan", profile={}, context={})

    assert result["usage"]["input_tokens"] == 85 + 280
    assert result["usage"]["output_tokens"] == 50 + 220
    assert result["cost_usd"] == pytest.approx(0.0005 + 0.0035)


@pytest.mark.asyncio
async def test_travel_agent_build_synthesis_system():
    """_build_synthesis_system should include trip-type-specific tips."""
    # Flight should have TSA tips
    flight_system = TravelAgent._build_synthesis_system("flight", "")
    assert "TSA" in flight_system

    # Road trip should have stop frequency tips
    road_system = TravelAgent._build_synthesis_system("road_trip", "")
    assert "stop" in road_system.lower()

    # Camping should have outdoor tips
    camping_system = TravelAgent._build_synthesis_system("camping", "")
    assert "tent" in camping_system.lower() or "campfire" in camping_system.lower()

    # Other types should have base content
    beach_system = TravelAgent._build_synthesis_system("beach", "")
    assert "Packing Checklist" in beach_system

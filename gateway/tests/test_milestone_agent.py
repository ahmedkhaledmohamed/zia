"""
Tests for MilestoneAgent (M5.5.3).

Validates safety routing (sick_day/growth_concern -> Claude), medical disclaimer,
artifact structure, and fallback defaults.
"""
import pytest
import json
from unittest.mock import patch
from gateway.agents.milestone_agent import MilestoneAgent, HEALTH_MODEL, MEDICAL_DISCLAIMER


def _make_planning_response(request_type="milestone_check", urgency="low"):
    return {
        "text": json.dumps({
            "request_type": request_type,
            "child_name": "Emma",
            "age_months": 18,
            "domain": "motor",
            "symptoms": ["not walking yet"] if request_type == "growth_concern" else [],
            "urgency": urgency,
        }),
        "usage": {"input_tokens": 80, "output_tokens": 40, "total_tokens": 120},
        "cost_usd": 0.0005,
        "meta": {"routed_model": "openai/gpt-4o-mini", "cache_hit": False},
    }


MOCK_SYNTHESIS_RESPONSE = {
    "text": "At 18 months, most children are starting to walk...",
    "usage": {"input_tokens": 200, "output_tokens": 150, "total_tokens": 350},
    "cost_usd": 0.002,
    "meta": {},
}


@pytest.mark.asyncio
async def test_milestone_agent_returns_valid_response():
    """MilestoneAgent should return text, usage, cost_usd, and meta."""
    agent = MilestoneAgent()

    profile = {
        "household": {"children": [{"age": 1.5, "name": "Emma"}]},
    }

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=_make_planning_response()), \
         patch("gateway.agents.routing.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Is my 18 month old on track?", profile=profile, context={})

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result


@pytest.mark.asyncio
async def test_milestone_agent_medical_disclaimer():
    """Response text should always end with medical disclaimer."""
    agent = MilestoneAgent()

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=_make_planning_response()), \
         patch("gateway.agents.routing.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Milestone check", profile={}, context={})

    assert result["text"].endswith(MEDICAL_DISCLAIMER)
    assert "not medical advice" in result["text"]


@pytest.mark.asyncio
async def test_milestone_agent_safety_routing_sick_day():
    """Sick day requests should route to Claude (HEALTH_MODEL) directly."""
    agent = MilestoneAgent()

    planning = _make_planning_response(request_type="sick_day", urgency="medium")

    # run_synthesis is the direct model call (not routed), used for safety-critical
    mock_synthesis = {
        "text": "For a fever, keep your child hydrated...",
        "usage": {"input_tokens": 200, "output_tokens": 150, "total_tokens": 350},
        "cost_usd": 0.003,
        "meta": {},
    }

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=planning), \
         patch("gateway.agents.milestone_agent.run_synthesis", return_value=mock_synthesis) as mock_synth:
        result = await agent.run(user_id=1, prompt="My child has a fever", profile={}, context={})

    # Verify run_synthesis was called with HEALTH_MODEL
    mock_synth.assert_called_once()
    call_kwargs = mock_synth.call_args[1]
    assert call_kwargs["model"] == HEALTH_MODEL

    # Meta should reflect safety routing
    assert result["meta"]["safety_routed"] is True
    assert result["meta"]["request_type"] == "sick_day"


@pytest.mark.asyncio
async def test_milestone_agent_safety_routing_growth_concern():
    """Growth concern requests should also route to Claude."""
    agent = MilestoneAgent()

    planning = _make_planning_response(request_type="growth_concern", urgency="low")

    mock_synthesis = {
        "text": "Children develop at different paces...",
        "usage": {"input_tokens": 200, "output_tokens": 150, "total_tokens": 350},
        "cost_usd": 0.003,
        "meta": {},
    }

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=planning), \
         patch("gateway.agents.milestone_agent.run_synthesis", return_value=mock_synthesis) as mock_synth:
        result = await agent.run(user_id=1, prompt="My child isn't walking yet at 18 months", profile={}, context={})

    mock_synth.assert_called_once()
    assert result["meta"]["safety_routed"] is True


@pytest.mark.asyncio
async def test_milestone_agent_non_safety_uses_routed():
    """Non-safety requests (milestone_check) should use run_synthesis_routed."""
    agent = MilestoneAgent()

    planning = _make_planning_response(request_type="milestone_check")

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=planning), \
         patch("gateway.agents.routing.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE) as mock_routed:
        result = await agent.run(user_id=1, prompt="What milestones at 18 months?", profile={}, context={})

    mock_routed.assert_called_once()
    assert result["meta"]["safety_routed"] is False


@pytest.mark.asyncio
async def test_milestone_agent_artifact_structure():
    """Artifact should be milestone_check with expected payload keys."""
    agent = MilestoneAgent()

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=_make_planning_response()), \
         patch("gateway.agents.routing.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Development check", profile={}, context={})

    artifact = result["meta"]["artifact"]
    assert artifact["type"] == "milestone_check"

    payload = artifact["payload"]
    assert "plan_text" in payload
    assert payload["child_name"] == "Emma"
    assert payload["age_months"] == 18
    assert payload["domain"] == "motor"
    assert payload["request_type"] == "milestone_check"


@pytest.mark.asyncio
async def test_milestone_agent_fallback_on_bad_json():
    """When planner returns invalid JSON, agent should use defaults."""
    agent = MilestoneAgent()

    bad_planning = {
        "text": "Let me help with milestones",
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "cost_usd": 0.0001,
        "meta": {},
    }

    with patch("gateway.agents.milestone_agent.run_planner_routed", return_value=bad_planning), \
         patch("gateway.agents.routing.run_synthesis_routed", return_value=MOCK_SYNTHESIS_RESPONSE):
        result = await agent.run(user_id=1, prompt="Is my child OK?", profile={}, context={})

    meta = result["meta"]
    assert meta["request_type"] == "milestone_check"
    assert meta["domain"] == "all"
    assert meta["urgency"] == "low"


@pytest.mark.asyncio
async def test_milestone_agent_build_synthesis_system():
    """_build_synthesis_system should return different prompts per type/urgency."""
    for req_type in ["milestone_check", "sick_day", "growth_concern", "general_health"]:
        for urgency in ["low", "medium", "high"]:
            system = MilestoneAgent._build_synthesis_system(req_type, urgency, "")
            assert isinstance(system, str)
            if urgency == "high":
                assert "CALL 911" in system

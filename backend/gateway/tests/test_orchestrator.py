"""
Tests for ParentingOrchestrator.

Validates intent-based routing, profile passthrough, streaming mode,
unknown-intent fallback, and usage metadata propagation.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from gateway.agents.orchestrator import ParentingOrchestrator


def _make_agent_result(text="Agent response", intent="generic", agent_name="generic_parenting"):
    return {
        "text": text,
        "usage": {"input_tokens": 50, "output_tokens": 80, "total_tokens": 130},
        "cost_usd": 0.001,
        "meta": {},
    }


SAMPLE_PROFILE = {
    "user_id": 1,
    "household": {
        "kids": [{"name": "Emma", "age_years": 4}],
    },
    "preferences": {},
}


@pytest.mark.asyncio
async def test_routes_to_correct_agent_based_on_intent():
    """Orchestrator routes meal-related prompts to MealPlannerAgent."""
    mock_db = MagicMock()
    orchestrator = ParentingOrchestrator(db=mock_db)

    mock_result = _make_agent_result(text="Here's your meal plan")
    meal_agent_mock = AsyncMock(return_value=mock_result)
    orchestrator.agents["meal_planning"].run = meal_agent_mock

    with patch("gateway.agents.orchestrator.classify_intent", return_value="meal_planning"):
        result = await orchestrator.run(
            user_id=1,
            prompt="Plan dinner for tonight",
            context={"profile": SAMPLE_PROFILE},
        )

    meal_agent_mock.assert_called_once()
    assert result["meta"]["intent"] == "meal_planning"
    assert result["meta"]["agent"] == "meal_planner"


@pytest.mark.asyncio
async def test_passes_profile_data_to_agent():
    """Orchestrator passes the profile from context to the agent's run method."""
    mock_db = MagicMock()
    orchestrator = ParentingOrchestrator(db=mock_db)

    mock_result = _make_agent_result()
    generic_agent_mock = AsyncMock(return_value=mock_result)
    orchestrator.agents["generic"].run = generic_agent_mock

    with patch("gateway.agents.orchestrator.classify_intent", return_value="generic"):
        await orchestrator.run(
            user_id=1,
            prompt="General advice",
            context={"profile": SAMPLE_PROFILE},
        )

    call_args = generic_agent_mock.call_args
    passed_profile = call_args[0][2]  # positional arg: user_id, prompt, profile, context
    assert passed_profile == SAMPLE_PROFILE


@pytest.mark.asyncio
async def test_handles_streaming_mode():
    """Orchestrator's run_streaming yields tokens then a final result."""
    mock_db = MagicMock()
    orchestrator = ParentingOrchestrator(db=mock_db)

    # Create a mock streaming agent
    async def mock_streaming(user_id, prompt, profile, context):
        yield ("Hello ", None)
        yield ("world", None)
        yield ("", {
            "text": "Hello world",
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            "cost_usd": 0.0005,
            "meta": {},
        })

    orchestrator.agents["generic"].run_streaming = mock_streaming

    with patch("gateway.agents.orchestrator.classify_intent", return_value="generic"):
        tokens = []
        final = None
        async for token, result in orchestrator.run_streaming(
            user_id=1,
            prompt="Tell me something",
            context={"profile": SAMPLE_PROFILE},
        ):
            if token:
                tokens.append(token)
            if result:
                final = result

    assert len(tokens) >= 1
    assert final is not None
    assert final["meta"]["intent"] == "generic"


@pytest.mark.asyncio
async def test_unknown_intent_falls_back_to_generic():
    """If classify_intent returns an unrecognized value, orchestrator uses generic agent."""
    mock_db = MagicMock()
    orchestrator = ParentingOrchestrator(db=mock_db)

    mock_result = _make_agent_result(text="Generic fallback response")
    generic_mock = AsyncMock(return_value=mock_result)
    orchestrator.agents["generic"].run = generic_mock

    with patch("gateway.agents.orchestrator.classify_intent", return_value="unknown_intent_xyz"):
        result = await orchestrator.run(
            user_id=1,
            prompt="Something unusual",
            context={"profile": SAMPLE_PROFILE},
        )

    generic_mock.assert_called_once()
    assert result["meta"]["agent"] == "generic_parenting"


@pytest.mark.asyncio
async def test_returns_usage_metadata():
    """Orchestrator response includes usage and cost_usd from the agent."""
    mock_db = MagicMock()
    orchestrator = ParentingOrchestrator(db=mock_db)

    mock_result = {
        "text": "Advice here",
        "usage": {"input_tokens": 100, "output_tokens": 150, "total_tokens": 250},
        "cost_usd": 0.005,
        "meta": {},
    }
    orchestrator.agents["generic"].run = AsyncMock(return_value=mock_result)

    with patch("gateway.agents.orchestrator.classify_intent", return_value="generic"):
        result = await orchestrator.run(
            user_id=1,
            prompt="Parenting tips",
            context={"profile": SAMPLE_PROFILE},
        )

    assert result["usage"]["total_tokens"] == 250
    assert result["cost_usd"] == 0.005
    assert "intent" in result["meta"]
    assert "agent" in result["meta"]

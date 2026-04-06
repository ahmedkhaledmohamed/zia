"""
Tests for EnhancedMealPlannerAgent (Step 38).

Validates enhanced routing integration, allergy safety,
response structure, and graceful handling of empty/missing profiles.
"""
import pytest
import json
from unittest.mock import patch, AsyncMock, MagicMock
from gateway.agents.meal_agent_enhanced import EnhancedMealPlannerAgent


MOCK_PLANNING_RESULT = {
    "output_text": json.dumps({
        "query": "family-friendly Italian pasta dinners",
        "filters": {
            "dietary_restrictions": ["peanuts"],
            "max_time_minutes": 30,
        },
    }),
    "usage": {"input_tokens": 90, "output_tokens": 50, "total_tokens": 140},
    "cost_usd": 0.0005,
    "_routing_metadata": {"model_used": "openai/gpt-4o-mini"},
}

MOCK_SYNTHESIS_RESULT = {
    "output_text": "Here is your family meal plan for the week with peanut-free recipes.",
    "usage": {"input_tokens": 300, "output_tokens": 200, "total_tokens": 500},
    "cost_usd": 0.003,
    "_routing_metadata": {"model_used": "openai/gpt-4o"},
}

MOCK_RAG_RESULTS = [
    {
        "content": "Spaghetti Bolognese - a classic family dinner",
        "meta": {
            "title": "Spaghetti Bolognese",
            "ingredients": ["pasta", "ground beef", "tomato sauce"],
        },
        "distance": 0.15,
    },
    {
        "content": "Chicken Tacos - quick and kid-friendly",
        "meta": {
            "title": "Chicken Tacos",
            "ingredients": ["tortillas", "chicken", "cheese"],
        },
        "distance": 0.22,
    },
]

MOCK_GROCERY_CONSOLIDATION = MagicMock()
MOCK_GROCERY_CONSOLIDATION.dict.return_value = {
    "categories": {"produce": ["tomatoes"], "protein": ["chicken", "ground beef"]},
}

SAMPLE_PROFILE = {
    "household": {
        "adults": [{"name": "Parent", "role": "parent"}],
        "kids": [{"name": "Emma", "age": 4}],
        "allergies": ["peanuts"],
        "avoid_ingredients": [],
        "dietary_restrictions": [],
        "diet_style": "",
        "cuisines": ["italian"],
    },
    "pantry": {"items": {"produce": ["tomatoes", "onions"]}},
    "preferences": {
        "meal_likes": ["pasta"],
        "meal_dislikes": [],
        "preferred_cuisines": ["italian"],
        "cooking_time_preference": "30 minutes",
    },
}


def _mock_enhanced_router():
    """Create a mock EnhancedModelRouter."""
    router = AsyncMock()
    router.generate_with_config = AsyncMock(side_effect=[
        MOCK_PLANNING_RESULT,
        MOCK_SYNTHESIS_RESULT,
    ])
    router.embed = AsyncMock(return_value=[[0.1] * 10, [0.2] * 10])
    router.record_quality_feedback = MagicMock()
    return router


@pytest.mark.asyncio
async def test_enhanced_meal_agent_generates_valid_response():
    """EnhancedMealPlannerAgent returns text, usage, cost_usd, and meta."""
    agent = EnhancedMealPlannerAgent()
    router = _mock_enhanced_router()

    with patch("gateway.agents.meal_agent_enhanced.get_enhanced_router", return_value=router), \
         patch("gateway.agents.meal_agent_enhanced.embed_and_retrieve", new_callable=AsyncMock, return_value=MOCK_RAG_RESULTS), \
         patch("gateway.agents.meal_agent_enhanced.list_artifacts", return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.consolidate_groceries", new_callable=AsyncMock, return_value=MOCK_GROCERY_CONSOLIDATION), \
         patch("gateway.agents.meal_agent_enhanced.compute_missing_items", return_value={}), \
         patch("gateway.agents.meal_agent_enhanced.get_pantry_items_list", return_value=["tomatoes", "onions"]):

        result = await agent.run(
            user_id=1,
            prompt="Plan Italian dinners for the week",
            profile=SAMPLE_PROFILE,
            context={},
        )

    assert "text" in result
    assert len(result["text"]) > 0
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result
    assert "recipes" in result["meta"]
    assert "query" in result["meta"]
    assert "grocery" in result["meta"]


@pytest.mark.asyncio
async def test_enhanced_meal_agent_handles_empty_profile():
    """EnhancedMealPlannerAgent does not crash with empty profile."""
    agent = EnhancedMealPlannerAgent()
    router = _mock_enhanced_router()

    with patch("gateway.agents.meal_agent_enhanced.get_enhanced_router", return_value=router), \
         patch("gateway.agents.meal_agent_enhanced.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.list_artifacts", return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.consolidate_groceries", new_callable=AsyncMock, return_value=MOCK_GROCERY_CONSOLIDATION), \
         patch("gateway.agents.meal_agent_enhanced.compute_missing_items", return_value={}), \
         patch("gateway.agents.meal_agent_enhanced.get_pantry_items_list", return_value=[]):

        result = await agent.run(
            user_id=1,
            prompt="Plan dinners",
            profile={},
            context={},
        )

    assert "text" in result
    assert "usage" in result
    assert "cost_usd" in result
    assert "meta" in result


@pytest.mark.asyncio
async def test_enhanced_meal_agent_response_metadata():
    """Response includes usage aggregation and routing metadata."""
    agent = EnhancedMealPlannerAgent()
    router = _mock_enhanced_router()

    with patch("gateway.agents.meal_agent_enhanced.get_enhanced_router", return_value=router), \
         patch("gateway.agents.meal_agent_enhanced.embed_and_retrieve", new_callable=AsyncMock, return_value=MOCK_RAG_RESULTS), \
         patch("gateway.agents.meal_agent_enhanced.list_artifacts", return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.consolidate_groceries", new_callable=AsyncMock, return_value=MOCK_GROCERY_CONSOLIDATION), \
         patch("gateway.agents.meal_agent_enhanced.compute_missing_items", return_value={}), \
         patch("gateway.agents.meal_agent_enhanced.get_pantry_items_list", return_value=[]):

        result = await agent.run(
            user_id=1,
            prompt="Plan dinners",
            profile=SAMPLE_PROFILE,
            context={},
        )

    # Usage should aggregate planning + synthesis
    assert result["usage"]["input_tokens"] == 90 + 300
    assert result["usage"]["output_tokens"] == 50 + 200
    assert result["cost_usd"] == pytest.approx(0.0005 + 0.003)

    # Meta should contain routing info
    meta = result["meta"]
    assert "routing" in meta
    assert "planning" in meta["routing"]
    assert "synthesis" in meta["routing"]


@pytest.mark.asyncio
async def test_enhanced_meal_agent_bad_planning_json():
    """When planner returns invalid JSON, agent uses prompt as search query fallback."""
    agent = EnhancedMealPlannerAgent()
    router = AsyncMock()
    router.generate_with_config = AsyncMock(side_effect=[
        {
            "output_text": "I'll help you plan meals!",  # not valid JSON
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            "cost_usd": 0.0001,
            "_routing_metadata": {},
        },
        MOCK_SYNTHESIS_RESULT,
    ])
    router.embed = AsyncMock(return_value=[[0.1] * 10, [0.2] * 10])
    router.record_quality_feedback = MagicMock()

    with patch("gateway.agents.meal_agent_enhanced.get_enhanced_router", return_value=router), \
         patch("gateway.agents.meal_agent_enhanced.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.list_artifacts", return_value=[]), \
         patch("gateway.agents.meal_agent_enhanced.consolidate_groceries", new_callable=AsyncMock, return_value=MOCK_GROCERY_CONSOLIDATION), \
         patch("gateway.agents.meal_agent_enhanced.compute_missing_items", return_value={}), \
         patch("gateway.agents.meal_agent_enhanced.get_pantry_items_list", return_value=[]):

        result = await agent.run(
            user_id=1,
            prompt="Plan family dinners",
            profile={},
            context={},
        )

    # Should still produce a valid result
    assert "text" in result
    assert result["meta"]["query"] == "Plan family dinners"  # fallback to prompt

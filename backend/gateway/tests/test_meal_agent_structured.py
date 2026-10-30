"""Exercise the active agent with fake providers and genuine plan validation."""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest


def hit(recipe_id="rice", ingredients=None):
    return {"distance": 0.1, "meta": {
        "recipe_id": recipe_id, "title": "Rice and beans", "servings": 4,
        "ingredients": ingredients or ["2 cups rice", "1 can beans"],
        "instructions": ["Cook rice in water until tender.", "Heat beans and serve over rice."],
    }}


@pytest.fixture
def agent(monkeypatch):
    from gateway.agents import meal_agent
    retrieve = AsyncMock(return_value=[hit()])
    llm = MagicMock(return_value={
        "text": '{"meals":[{"recipe_id":"rice","servings":6}]}',
        "usage": {"total_tokens": 100}, "cost_usd": 0.001,
    })
    monkeypatch.setattr(meal_agent, "embed_and_retrieve", retrieve)
    monkeypatch.setattr(meal_agent, "call_llm_chat", llm)
    monkeypatch.setattr(meal_agent, "choose_model", lambda *a: "test/model")
    return meal_agent.MealPlannerAgent(), retrieve, llm, meal_agent


@pytest.mark.asyncio
async def test_active_stream_returns_validated_recipes_and_matching_groceries(agent):
    planner, _, llm, _ = agent
    events = [event async for event in planner.run_streaming(
        1, "Plan 1 dinner", {}, {"plan_duration": 1, "servings": 6,
                                  "conversation_history": [{"role": "user", "content": "Keep rice"}]},
    )]
    result = events[-1][1]
    plan = result["meta"]["meal_plan"]
    assert plan["meals"][0]["recipe_id"] == "rice"
    assert plan["meals"][0]["ingredients"][0]["quantity"] == 3
    assert plan["groceries"][0]["quantity"] == 3
    assert result["meta"]["days"][0]["recipe_id"] == "rice"
    assert "3 cup rice" in result["text"]
    prompt = json.loads(llm.call_args.kwargs["messages"][1]["content"])
    assert prompt["conversation_history"][0]["content"] == "Keep rice"
    assert prompt["recipes"][0]["instructions"][0] == "Cook rice in water until tender."


@pytest.mark.asyncio
async def test_invalid_selection_emits_no_unvalidated_tokens(agent):
    planner, _, llm, _ = agent
    llm.return_value["text"] = '{"meals":[{"recipe_id":"invented","servings":6}]}'
    events = []
    with pytest.raises(ValueError, match="outside"):
        async for event in planner.run_streaming(1, "Dinner", {}, {"plan_duration": 1, "servings": 6}):
            events.append(event)
    assert events == []


@pytest.mark.asyncio
@pytest.mark.parametrize("configured", [
    "together/meta-llama/Llama-3.3-70B-Instruct-Turbo",
    "together/Qwen/Qwen3.5-9B",
    "openai/gpt-4o-mini",
])
async def test_unavailable_meal_model_migrates_to_structured_selection(agent, monkeypatch, configured):
    planner, _, llm, module = agent
    monkeypatch.setattr(module, "choose_model", lambda *args: configured)
    result = await planner.run(1, "Plan 1 dinner", {}, {"plan_duration": 1, "servings": 6})
    expected = "together/Qwen/Qwen3.5-9B" if configured.startswith("together/") else configured
    assert llm.call_args.kwargs["model"] == expected
    assert result["meta"]["planning_model"] == expected
    assert result["meta"]["meal_plan"]["meals"][0]["recipe_id"] == "rice"
    if expected.startswith("together/"):
        assert llm.call_args.kwargs["response_schema"] == module.PlanSelection.model_json_schema()
    else:
        assert "response_schema" not in llm.call_args.kwargs


@pytest.mark.asyncio
async def test_excluded_recipe_never_reaches_model(agent):
    planner, retrieve, llm, _ = agent
    retrieve.return_value = [hit("cheese", ["2 cups cheddar"]), hit()]
    result = await planner.run(1, "Dinner", {"preferences": {"diet": {"allergies": ["milk"]}}},
                               {"plan_duration": 1, "servings": 6})
    prompt = json.loads(llm.call_args.kwargs["messages"][1]["content"])
    assert [r["recipe_id"] for r in prompt["recipes"]] == ["rice"]
    assert "allergen-safe" in result["text"]  # Explains the limit; never certifies safety.


@pytest.mark.asyncio
async def test_no_recipe_sources_cannot_fall_back_to_invented_meals(agent, monkeypatch):
    planner, retrieve, llm, module = agent
    monkeypatch.setattr(module, "_catalog", dict)
    retrieve.return_value = []
    with pytest.raises(ValueError, match="No complete recipes"):
        await planner.run(1, "Dinner", {}, {"plan_duration": 1, "servings": 6})
    llm.assert_not_called()


def test_incomplete_index_record_is_rejected_instead_of_inventing_instructions(agent):
    module = agent[3]
    assert module.recipe_candidates([{"meta": {"recipe_id": "unknown", "title": "Dinner",
                                          "ingredients": ["2 cups rice"], "servings": 4}}], {}) == {}


def test_requested_size_uses_user_days_and_household_servings(agent):
    module = agent[3]
    assert module.requested_size("Plan 3 kid-friendly dinners", {"household": {
        "adults": [{}, {}], "kids": [{}, {}],
    }}, {}) == (3, 4)


@pytest.mark.asyncio
async def test_legacy_android_exclusions_and_servings_reach_the_real_agent(agent):
    planner, retrieve, llm, _ = agent
    retrieve.return_value = [hit("cheese", ["2 cups cheddar"]), hit()]
    llm.return_value["text"] = '{"meals":[{"recipe_id":"rice","servings":3}]}'
    result = await planner.run(1, "Plan 1 dinner", {
        "household": {"adults": 2, "kids": [{"age": 3}]},
        "preferences": {"allergies": ["Milk"]},
    }, {"plan_duration": 1})
    prompt = json.loads(llm.call_args.kwargs["messages"][1]["content"])
    assert [r["recipe_id"] for r in prompt["recipes"]] == ["rice"]
    assert prompt["servings"] == 3
    assert result["meta"]["meal_plan"]["meals"][0]["servings"] == 3
    assert "allergen-safe" in result["text"]


@pytest.mark.asyncio
async def test_incomplete_index_uses_complete_existing_recipe_records(agent):
    planner, retrieve, llm, _ = agent
    retrieve.return_value = [hit("placeholder")]
    retrieve.return_value[0]["meta"]["instructions"] = ["Cook the main ingredient until done."]
    llm.return_value["text"] = '{"meals":[{"recipe_id":"exp-classic-chicken-tenders","servings":4}]}'
    result = await planner.run(1, "Plan dinner", {}, {"plan_duration": 1, "servings": 4})
    request = json.loads(llm.call_args.kwargs["messages"][1]["content"])
    assert "placeholder" not in [r["recipe_id"] for r in request["recipes"]]
    meal = result["meta"]["meal_plan"]["meals"][0]
    assert meal["recipe_id"] == "exp-classic-chicken-tenders"
    assert meal["ingredients"][0]["quantity"] == 1.5
    assert all("main ingredient" not in step for step in meal["instructions"])

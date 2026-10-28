"""CRITICAL safety tests: verify all food-handling agents include allergens in prompts.

These tests ensure that when a profile has allergies, every agent that generates
food-related content will include those allergens in the prompt sent to the LLM.
A failure here means a safety regression — the LLM could suggest food containing
allergens the family must avoid.

Agents tested:
- MealPlannerAgent  (uses preferences.diet.allergies + household.children[].dietary_restrictions)
- SchoolAgent       (uses household.children[].dietary_restrictions)
- EventAgent        (uses household.children[].dietary_restrictions)
"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Common allergens (FDA top 9)
# ---------------------------------------------------------------------------
COMMON_ALLERGENS = [
    "peanuts",
    "tree nuts",
    "milk",
    "eggs",
    "wheat",
    "soy",
    "fish",
    "shellfish",
    "sesame",
]


def _make_routed_result(text="{}"):
    """Build a minimal result dict that run_planner_routed / run_synthesis_routed return."""
    return {
        "text": text,
        "usage": {"input_tokens": 10, "output_tokens": 10, "total_tokens": 20},
        "cost_usd": 0.001,
        "meta": {"routed_model": "gpt-4o-mini", "cache_hit": False},
    }


# ============================================================================
# MealPlannerAgent — allergy safety
# ============================================================================
class TestMealPlannerAllergens:
    """Household exclusions constrain candidates before any model selection."""

    @pytest.fixture
    def meal_agent(self, monkeypatch):
        from gateway.agents import meal_agent
        safe = {"distance": 0.1, "meta": {
            "recipe_id": "rice", "title": "Rice", "servings": 4,
            "ingredients": ["2 cups rice"],
            "instructions": ["Simmer rice in water until tender."],
        }}
        retrieve = AsyncMock(return_value=[safe])
        llm = MagicMock(return_value=_make_routed_result(
            '{"meals":[{"recipe_id":"rice","servings":4}]}'
        ))
        monkeypatch.setattr(meal_agent, "embed_and_retrieve", retrieve)
        monkeypatch.setattr(meal_agent, "call_llm_chat", llm)
        monkeypatch.setattr(meal_agent, "choose_model", lambda *args: "test/model")
        return meal_agent.MealPlannerAgent(), retrieve, llm

    @pytest.mark.parametrize("allergen", COMMON_ALLERGENS)
    @pytest.mark.asyncio
    async def test_allergen_is_excluded_from_model_candidates(self, meal_agent, allergen):
        import json
        agent, retrieve, llm = meal_agent
        retrieve.return_value.append({"meta": {
            "recipe_id": "excluded", "title": "Excluded recipe", "servings": 4,
            "ingredients": [f"1 cup {allergen}"], "instructions": ["Stir ingredients together."],
        }})
        profile = {"preferences": {"diet": {"allergies": [allergen]}}}
        result = await agent.run(1, "Plan dinner", profile, {"plan_duration": 1, "servings": 4})
        request = json.loads(llm.call_args.kwargs["messages"][1]["content"])
        assert request["profile"]["preferences"]["diet"]["allergies"] == [allergen]
        assert [r["recipe_id"] for r in request["recipes"]] == ["rice"]
        assert [m["recipe_id"] for m in result["meta"]["meal_plan"]["meals"]] == ["rice"]

    @pytest.mark.asyncio
    async def test_multiple_allergens_all_appear(self, meal_agent):
        import json
        agent, _, llm = meal_agent
        allergens = ["peanuts", "milk", "shellfish"]
        await agent.run(1, "Dinner", {"preferences": {"diet": {"allergies": allergens}}},
                        {"plan_duration": 1, "servings": 4})
        request = json.loads(llm.call_args.kwargs["messages"][1]["content"])
        assert request["profile"]["preferences"]["diet"]["allergies"] == allergens

    @pytest.mark.asyncio
    async def test_empty_allergies_no_crash(self, meal_agent):
        agent, _, _ = meal_agent
        result = await agent.run(1, "Dinner", {"preferences": {"diet": {"allergies": []}}},
                                 {"plan_duration": 1, "servings": 4})
        assert result["meta"]["meal_plan"]["meals"][0]["recipe_id"] == "rice"

    @pytest.mark.asyncio
    async def test_legacy_children_restrictions_exclude_candidates(self, meal_agent):
        agent, retrieve, _ = meal_agent
        retrieve.return_value.append({"meta": {
            "recipe_id": "nuts", "title": "Almond rice", "servings": 4,
            "ingredients": ["1 cup almonds"], "instructions": ["Combine with cooked rice."],
        }})
        profile = {"household": {"children": [{"dietary_restrictions": ["tree nuts"]}]}}
        result = await agent.run(1, "Dinner", profile, {"plan_duration": 1, "servings": 4})
        assert result["meta"]["num_recipes_retrieved"] == 1


# ============================================================================
# SchoolAgent — allergy safety
# ============================================================================
class TestSchoolAgentAllergens:
    """Verify SchoolAgent includes allergens in LLM prompts."""

    @pytest.mark.parametrize("allergen", COMMON_ALLERGENS)
    @pytest.mark.asyncio
    async def test_single_allergen_in_school_prompts(self, allergen):
        """SchoolAgent synthesis prompt must mention the allergen."""
        profile = {
            "household": {
                "children": [{"name": "Child", "age": 6, "dietary_restrictions": [allergen]}],
            },
            "preferences": {},
        }
        context = {"time": {}}

        captured = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result('{"request_type": "lunch_plan"}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result("Lunch plan.")

        with patch("gateway.agents.school_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.school_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.school_agent.build_time_hints_for_chores", return_value=[]), \
             patch("gateway.agents.school_agent.get_language_instruction", return_value=""):

            from gateway.agents.school_agent import SchoolAgent
            agent = SchoolAgent()
            await agent.run(user_id=1, prompt="Plan school lunches", profile=profile, context=context)

        all_text = " ".join(captured).lower()
        assert allergen.lower() in all_text, (
            f"Allergen '{allergen}' not found in SchoolAgent prompts"
        )

    @pytest.mark.asyncio
    async def test_school_empty_allergies_no_crash(self):
        """SchoolAgent should not crash when children have no restrictions."""
        profile = {
            "household": {"children": [{"name": "Child", "age": 7, "dietary_restrictions": []}]},
            "preferences": {},
        }
        context = {"time": {}}

        with patch("gateway.agents.school_agent.run_planner_routed", return_value=_make_routed_result('{"request_type":"lunch_plan"}')), \
             patch("gateway.agents.school_agent.run_synthesis_routed", return_value=_make_routed_result("Plan.")), \
             patch("gateway.agents.school_agent.build_time_hints_for_chores", return_value=[]), \
             patch("gateway.agents.school_agent.get_language_instruction", return_value=""):

            from gateway.agents.school_agent import SchoolAgent
            agent = SchoolAgent()
            result = await agent.run(user_id=1, prompt="Plan lunches", profile=profile, context=context)

        assert "text" in result


# ============================================================================
# EventAgent — allergy safety
# ============================================================================
class TestEventAgentAllergens:
    """Verify EventAgent includes allergens in LLM prompts."""

    @pytest.mark.parametrize("allergen", COMMON_ALLERGENS)
    @pytest.mark.asyncio
    async def test_single_allergen_in_event_prompts(self, allergen):
        """EventAgent synthesis prompt must mention the allergen for menu safety."""
        profile = {
            "household": {
                "children": [{"name": "Child", "age": 5, "dietary_restrictions": [allergen]}],
            },
            "preferences": {},
        }
        context = {"time": {}}

        captured = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result('{"event_type": "birthday_party"}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result("Party plan.")

        with patch("gateway.agents.event_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.event_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.event_agent.build_time_hints_for_chores", return_value=[]), \
             patch("gateway.agents.event_agent.get_language_instruction", return_value=""):

            from gateway.agents.event_agent import EventAgent
            agent = EventAgent()
            await agent.run(user_id=1, prompt="Plan a birthday party", profile=profile, context=context)

        all_text = " ".join(captured).lower()
        assert allergen.lower() in all_text, (
            f"Allergen '{allergen}' not found in EventAgent prompts"
        )

    @pytest.mark.asyncio
    async def test_event_multiple_allergens(self):
        """EventAgent must include all allergens when there are several."""
        allergens = ["peanuts", "eggs", "sesame"]
        profile = {
            "household": {
                "children": [{"name": "Child", "age": 5, "dietary_restrictions": allergens}],
            },
            "preferences": {},
        }
        context = {"time": {}}

        captured = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result('{"event_type": "birthday_party"}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result("Plan.")

        with patch("gateway.agents.event_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.event_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.event_agent.build_time_hints_for_chores", return_value=[]), \
             patch("gateway.agents.event_agent.get_language_instruction", return_value=""):

            from gateway.agents.event_agent import EventAgent
            agent = EventAgent()
            await agent.run(user_id=1, prompt="Plan a party", profile=profile, context=context)

        all_text = " ".join(captured).lower()
        for a in allergens:
            assert a in all_text, f"Allergen '{a}' missing from EventAgent prompts"

    @pytest.mark.asyncio
    async def test_event_empty_allergies_no_crash(self):
        """EventAgent should not crash when children have no restrictions."""
        profile = {
            "household": {"children": [{"name": "Child", "age": 5, "dietary_restrictions": []}]},
            "preferences": {},
        }
        context = {"time": {}}

        with patch("gateway.agents.event_agent.run_planner_routed", return_value=_make_routed_result('{"event_type":"birthday_party"}')), \
             patch("gateway.agents.event_agent.run_synthesis_routed", return_value=_make_routed_result("Plan.")), \
             patch("gateway.agents.event_agent.build_time_hints_for_chores", return_value=[]), \
             patch("gateway.agents.event_agent.get_language_instruction", return_value=""):

            from gateway.agents.event_agent import EventAgent
            agent = EventAgent()
            result = await agent.run(user_id=1, prompt="Plan party", profile=profile, context=context)

        assert "text" in result

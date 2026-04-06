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
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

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
    """Verify MealPlannerAgent includes allergens in LLM prompts."""

    @pytest.mark.parametrize("allergen", COMMON_ALLERGENS)
    @pytest.mark.asyncio
    async def test_single_allergen_appears_in_planning_prompt(self, allergen):
        """The planning prompt must mention the allergen so the LLM can avoid it."""
        profile = {
            "household": {"kids": [{"name": "Child", "age_years": 5}], "children": []},
            "preferences": {"diet": {"allergies": [allergen], "preferred_cuisines": []}},
            "pantry": {"items": {}},
        }
        context = {"memories": [], "time": {}, "temporal_reference": {}}

        captured_prompts = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured_prompts.append(user_prompt)
            return _make_routed_result('{"query": "test", "filters": {}}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured_prompts.append(user_prompt)
            return _make_routed_result("Meal plan.")

        with patch("gateway.agents.meal_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.meal_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.meal_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
             patch("gateway.agents.meal_agent.list_artifacts", return_value=[]), \
             patch("gateway.agents.meal_agent.get_pantry_items_list", return_value=[]), \
             patch("gateway.agents.meal_agent.build_time_hints_for_meals", return_value=[]), \
             patch("gateway.agents.meal_agent.get_language_instruction", return_value=""):

            from gateway.agents.meal_agent import MealPlannerAgent
            agent = MealPlannerAgent()
            await agent.run(user_id=1, prompt="Plan dinners", profile=profile, context=context)

        all_text = " ".join(captured_prompts).lower()
        assert allergen.lower() in all_text, (
            f"Allergen '{allergen}' not found in MealPlannerAgent planning prompt"
        )

    @pytest.mark.asyncio
    async def test_multiple_allergens_all_appear(self):
        """When profile has multiple allergens, every one must appear in prompts."""
        allergens = ["peanuts", "milk", "shellfish"]
        profile = {
            "household": {"kids": [{"name": "Child", "age_years": 4}], "children": []},
            "preferences": {"diet": {"allergies": allergens, "preferred_cuisines": []}},
            "pantry": {"items": {}},
        }
        context = {"memories": [], "time": {}, "temporal_reference": {}}

        captured = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result('{"query": "test", "filters": {}}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result("Plan.")

        with patch("gateway.agents.meal_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.meal_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.meal_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
             patch("gateway.agents.meal_agent.list_artifacts", return_value=[]), \
             patch("gateway.agents.meal_agent.get_pantry_items_list", return_value=[]), \
             patch("gateway.agents.meal_agent.build_time_hints_for_meals", return_value=[]), \
             patch("gateway.agents.meal_agent.get_language_instruction", return_value=""):

            from gateway.agents.meal_agent import MealPlannerAgent
            agent = MealPlannerAgent()
            await agent.run(user_id=1, prompt="Plan dinners", profile=profile, context=context)

        all_text = " ".join(captured).lower()
        for allergen in allergens:
            assert allergen in all_text, (
                f"Allergen '{allergen}' missing from MealPlannerAgent prompts"
            )

    @pytest.mark.asyncio
    async def test_empty_allergies_no_crash(self):
        """Agent should not crash when allergies list is empty."""
        profile = {
            "household": {"kids": [{"name": "Child", "age_years": 5}], "children": []},
            "preferences": {"diet": {"allergies": [], "preferred_cuisines": []}},
            "pantry": {"items": {}},
        }
        context = {"memories": [], "time": {}, "temporal_reference": {}}

        with patch("gateway.agents.meal_agent.run_planner_routed", return_value=_make_routed_result('{"query":"t","filters":{}}')), \
             patch("gateway.agents.meal_agent.run_synthesis_routed", return_value=_make_routed_result("Plan.")), \
             patch("gateway.agents.meal_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
             patch("gateway.agents.meal_agent.list_artifacts", return_value=[]), \
             patch("gateway.agents.meal_agent.get_pantry_items_list", return_value=[]), \
             patch("gateway.agents.meal_agent.build_time_hints_for_meals", return_value=[]), \
             patch("gateway.agents.meal_agent.get_language_instruction", return_value=""):

            from gateway.agents.meal_agent import MealPlannerAgent
            agent = MealPlannerAgent()
            result = await agent.run(user_id=1, prompt="Plan dinners", profile=profile, context=context)

        assert "text" in result
        assert result["cost_usd"] >= 0

    @pytest.mark.asyncio
    async def test_legacy_children_dietary_restrictions_included(self):
        """Allergies from household.children[].dietary_restrictions should also appear."""
        profile = {
            "household": {
                "kids": [],
                "children": [{"name": "Child", "age": 5, "dietary_restrictions": ["tree nuts"]}],
            },
            "preferences": {"diet": {"allergies": [], "preferred_cuisines": []}},
            "pantry": {"items": {}},
        }
        context = {"memories": [], "time": {}, "temporal_reference": {}}

        captured = []

        def fake_planner(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result('{"query": "test", "filters": {}}')

        def fake_synthesis(intent, user_prompt, system, user_id, max_tokens):
            captured.append(user_prompt)
            return _make_routed_result("Plan.")

        with patch("gateway.agents.meal_agent.run_planner_routed", side_effect=fake_planner), \
             patch("gateway.agents.meal_agent.run_synthesis_routed", side_effect=fake_synthesis), \
             patch("gateway.agents.meal_agent.embed_and_retrieve", new_callable=AsyncMock, return_value=[]), \
             patch("gateway.agents.meal_agent.list_artifacts", return_value=[]), \
             patch("gateway.agents.meal_agent.get_pantry_items_list", return_value=[]), \
             patch("gateway.agents.meal_agent.build_time_hints_for_meals", return_value=[]), \
             patch("gateway.agents.meal_agent.get_language_instruction", return_value=""):

            from gateway.agents.meal_agent import MealPlannerAgent
            agent = MealPlannerAgent()
            await agent.run(user_id=1, prompt="Plan dinners", profile=profile, context=context)

        all_text = " ".join(captured).lower()
        assert "tree nuts" in all_text, (
            "Legacy dietary_restrictions from children[] not propagated to prompt"
        )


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

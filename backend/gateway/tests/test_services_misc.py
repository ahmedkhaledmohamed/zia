"""Misc service tests: time_context, localization, usage_summary, share_formatter.

Tests pure-logic functions that don't require database access.
"""
from datetime import time, date, datetime, timezone
from unittest.mock import patch, MagicMock

from gateway.services.time_context import (
    _get_time_of_day,
    _get_meal_context,
    get_time_context,
)
from gateway.services.localization import (
    get_language_instruction,
    get_language_name,
)
from gateway.services.share_formatter import (
    format_meal_plan,
    format_grocery_list,
    format_artifact_for_share,
)
from gateway.services.usage_summary import (
    get_intent_from_graph,
    USAGE_TIERS,
)


class TestTimeContext:
    """Tests for time_context service."""

    def test_morning_period(self):
        result = _get_time_of_day(time(9, 30))
        assert result["period"] == "morning"
        assert result["is_daytime"] is True

    def test_afternoon_period(self):
        result = _get_time_of_day(time(15, 0))
        assert result["period"] == "afternoon"

    def test_evening_period(self):
        result = _get_time_of_day(time(20, 0))
        assert result["period"] == "evening"
        assert result["is_bedtime_window"] is True

    def test_night_period(self):
        result = _get_time_of_day(time(2, 0))
        assert result["period"] == "night"
        assert result["is_daytime"] is False

    def test_early_morning_period(self):
        result = _get_time_of_day(time(6, 0))
        assert result["period"] == "early_morning"

    def test_meal_context_breakfast(self):
        result = _get_meal_context(time(8, 0))
        assert result["current_meal"] == "breakfast"
        assert result["is_breakfast_time"] is True

    def test_meal_context_dinner(self):
        result = _get_meal_context(time(18, 0))
        assert result["current_meal"] == "dinner"
        assert result["is_dinner_time"] is True

    def test_get_time_context_returns_all_keys(self):
        ctx = get_time_context(user_timezone="America/New_York")
        assert "current" in ctx
        assert "time_of_day" in ctx
        assert "day_type" in ctx
        assert "meal_context" in ctx
        assert "season" in ctx
        assert "school_context" in ctx


class TestLocalization:
    """Tests for localization service."""

    def test_english_returns_empty(self):
        instruction = get_language_instruction({"language": "en"})
        assert instruction == ""

    def test_spanish_returns_instruction(self):
        instruction = get_language_instruction({"language": "es"})
        assert "Spanish" in instruction
        assert "LANGUAGE" in instruction

    def test_no_language_key_defaults_to_empty(self):
        instruction = get_language_instruction({})
        assert instruction == ""

    def test_unsupported_language_returns_generic(self):
        instruction = get_language_instruction({"language": "fr"})
        assert "fr" in instruction

    def test_get_language_name_english(self):
        assert get_language_name({"language": "en"}) == "English"

    def test_get_language_name_spanish(self):
        assert get_language_name({"language": "es"}) == "Spanish (Latin American)"


class TestShareFormatter:
    """Tests for share_formatter service."""

    def test_meal_plan_includes_footer(self):
        text = format_meal_plan("Weekly Plan", {"plan_text": "Monday: Pasta"})
        assert "Zia" in text
        assert "Weekly Plan" in text

    def test_grocery_list_format(self):
        payload = {
            "aisles": {
                "Produce": ["Tomatoes", "Lettuce"],
                "Dairy": ["Milk"],
            }
        }
        text = format_grocery_list("Shopping List", payload)
        assert "Tomatoes" in text
        assert "Milk" in text

    def test_artifact_for_share_dispatches_meal_plan(self):
        text = format_artifact_for_share(
            artifact_type="meal_plan",
            title="Dinner Plan",
            payload={"plan_text": "Friday: Tacos"},
        )
        assert "Dinner Plan" in text
        assert "Zia" in text

    def test_share_formatter_spanish_footer(self):
        text = format_meal_plan("Plan Semanal", {"plan_text": "Lunes: Pasta"}, lang="es")
        assert "Zia" in text
        # Spanish footer should appear
        assert "Planificado" in text or "zia-app.com" in text


class TestUsageSummary:
    """Tests for usage_summary helpers (no DB needed)."""

    def test_intent_from_graph_meals(self):
        assert get_intent_from_graph("meals") == "meals"
        assert get_intent_from_graph("meal_planning") == "meals"

    def test_intent_from_graph_routines(self):
        assert get_intent_from_graph("routines") == "routines"
        assert get_intent_from_graph("bedtime_routine") == "routines"

    def test_intent_from_graph_unknown_defaults_to_generic(self):
        assert get_intent_from_graph("something_unknown") == "generic"

    def test_usage_tiers_have_required_keys(self):
        for tier_name, tier in USAGE_TIERS.items():
            assert "max_requests" in tier, f"{tier_name} missing max_requests"
            assert "max_tokens" in tier, f"{tier_name} missing max_tokens"
            assert "display_name" in tier, f"{tier_name} missing display_name"

    def test_premium_alias_equals_pro(self):
        assert USAGE_TIERS["premium"] is USAGE_TIERS["pro"]

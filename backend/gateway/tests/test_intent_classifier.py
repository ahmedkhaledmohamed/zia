"""
Tests for intent classifier (keyword-based).

Validates correct routing for all supported intents, ambiguous input
fallback, and mode override precedence.
"""
import pytest

from gateway.agents.intent import classify_intent


class TestKeywordClassification:
    """Verify keyword-based intent routing for each domain."""

    def test_meal_planning_intent(self):
        """'Plan dinner for tonight' should route to meal_planning."""
        assert classify_intent("Plan dinner for tonight") == "meal_planning"

    def test_routines_intent(self):
        """'Set up a bedtime routine' should route to routines."""
        assert classify_intent("Set up a bedtime routine") == "routines"

    def test_chores_intent(self):
        """'Chore chart for kids' should route to chores."""
        assert classify_intent("Chore chart for kids") == "chores"

    def test_activities_intent(self):
        """'Fun rainy day activities' should route to activities."""
        assert classify_intent("Fun rainy day activities") == "activities"

    def test_travel_intent(self):
        """'Pack for our beach trip' should route to travel."""
        assert classify_intent("Pack for our beach trip") == "travel"

    def test_school_intent(self):
        """'School lunch ideas' should route to school."""
        assert classify_intent("School lunch ideas") == "school"

    def test_health_intent(self):
        """'My child has a fever' should route to health."""
        assert classify_intent("My child has a fever") == "health"

    def test_events_intent(self):
        """'Birthday party planning' should route to events."""
        assert classify_intent("Birthday party planning") == "events"

    def test_create_does_not_match_eat_keyword(self):
        """'Create a bedtime routine' should NOT match meals intent via 'eat' in 'Create'."""
        result = classify_intent("Create a bedtime routine")
        assert result != "meal_planning"
        assert result == "routines"

    def test_repeat_does_not_match_eat_keyword(self):
        """'Repeat yesterday's routine' should NOT match meals via 'eat' in 'Repeat'."""
        result = classify_intent("Repeat yesterday's routine")
        assert result != "meal_planning"
        assert result == "routines"

    def test_ambiguous_falls_back_to_generic(self):
        """'help with parenting' has no strong keywords, should fall back to generic."""
        assert classify_intent("help with parenting") == "generic"

    def test_mode_override_takes_precedence(self):
        """When context has an explicit mode, it overrides keyword classification."""
        # The prompt mentions 'dinner' (meal keyword) but mode says routines
        result = classify_intent(
            "Plan dinner for tonight",
            context={"mode": "routines"},
        )
        assert result == "routines"


class TestModeOverrideAllIntents:
    """Verify that every supported mode value correctly overrides keywords."""

    @pytest.mark.parametrize("mode,expected", [
        ("meals", "meal_planning"),
        ("routines", "routines"),
        ("chores", "chores"),
        ("briefing", "briefing"),
        ("activities", "activities"),
        ("school", "school"),
        ("health", "health"),
        ("events", "events"),
        ("travel", "travel"),
    ])
    def test_mode_overrides(self, mode, expected):
        result = classify_intent("some generic text", context={"mode": mode})
        assert result == expected

"""Tests for M9.2 Spanish localization — per-agent language instructions."""
import re

from gateway.services.localization import (
    get_agent_language_instruction,
    AGENT_INSTRUCTIONS_ES,
)


class TestAgentLanguageInstructionES:
    """Tests for get_agent_language_instruction with Spanish."""

    def test_es_meal_planning_returns_spanish(self):
        result = get_agent_language_instruction("es", "meal_planning")
        assert result == AGENT_INSTRUCTIONS_ES["meal_planning"]
        assert "español" in result

    def test_es_routines_contains_espanol(self):
        result = get_agent_language_instruction("es", "routines")
        assert "español" in result

    def test_en_meal_planning_returns_empty(self):
        result = get_agent_language_instruction("en", "meal_planning")
        assert result == ""

    def test_es_unknown_agent_returns_generic(self):
        result = get_agent_language_instruction("es", "unknown_agent")
        assert result == AGENT_INSTRUCTIONS_ES["generic"]
        assert "español" in result

    def test_all_agent_types_have_spanish_instructions(self):
        expected_agents = [
            "meal_planning",
            "routines",
            "chores",
            "activities",
            "school",
            "health",
            "events",
            "travel",
            "generic",
            "briefing",
            "weekly_review",
        ]
        for agent in expected_agents:
            instruction = get_agent_language_instruction("es", agent)
            assert instruction, f"Missing Spanish instruction for {agent}"

    def test_spanish_instructions_do_not_contain_english_keywords(self):
        english_words = re.compile(r"\b(respond|answer|reply|please)\b", re.IGNORECASE)
        for agent_type, instruction in AGENT_INSTRUCTIONS_ES.items():
            assert not english_words.search(instruction), (
                f"Agent '{agent_type}' instruction contains English: {instruction}"
            )

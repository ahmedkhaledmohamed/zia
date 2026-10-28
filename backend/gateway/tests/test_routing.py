"""
Tests for gateway.agents.routing module.

Validates model selection (choose_model), run_planner_routed,
run_synthesis_routed, cache key generation, and cache behavior.
"""
import os
import json
import pytest
from unittest.mock import patch, MagicMock

from gateway.agents.routing import (
    choose_model,
    run_planner_routed,
    run_synthesis_routed,
    _cache_key,
    _should_cache,
)


MOCK_LLM_RESULT = {
    "text": '{"query": "quick family dinner"}',
    "usage": {"input_tokens": 50, "output_tokens": 30, "total_tokens": 80},
    "cost_usd": 0.0003,
}


class TestChooseModel:
    """Tests for choose_model routing heuristic."""

    def test_short_planner_prompt_uses_cheap_model(self):
        """Short planner prompts should route to the cheap model."""
        with patch.dict(os.environ, {
            "ROUTING_CHEAP_MODEL": "openai/gpt-4o-mini",
            "ROUTING_EXPENSIVE_MODEL": "openai/gpt-4o",
            "ROUTING_PLANNER_CHEAP_THRESHOLD_CHARS": "220",
        }):
            model = choose_model("planner", "meal_planning", "Plan dinner")
            assert model == "openai/gpt-4o-mini"

    def test_long_planner_prompt_uses_expensive_model(self):
        """Long planner prompts should route to the expensive model."""
        long_prompt = "x" * 300
        with patch.dict(os.environ, {
            "ROUTING_CHEAP_MODEL": "openai/gpt-4o-mini",
            "ROUTING_EXPENSIVE_MODEL": "openai/gpt-4o",
            "ROUTING_PLANNER_CHEAP_THRESHOLD_CHARS": "220",
        }):
            model = choose_model("planner", "routines", long_prompt)
            assert model == "openai/gpt-4o"

    def test_synthesis_uses_different_threshold(self):
        """Synthesis step uses ROUTING_SYNTH_CHEAP_THRESHOLD_CHARS."""
        # 170 chars: above default synth threshold (160) -> expensive
        prompt = "x" * 170
        with patch.dict(os.environ, {
            "ROUTING_CHEAP_MODEL": "openai/gpt-4o-mini",
            "ROUTING_EXPENSIVE_MODEL": "openai/gpt-4o",
            "ROUTING_SYNTH_CHEAP_THRESHOLD_CHARS": "160",
        }):
            model = choose_model("synthesis", "generic", prompt)
            assert model == "openai/gpt-4o"


class TestRunPlannerRouted:
    """Tests for run_planner_routed."""

    def test_returns_valid_response_structure(self):
        """run_planner_routed returns text, usage, cost_usd, and meta."""
        with patch("gateway.agents.routing._cache_get", return_value=None), \
             patch("gateway.agents.routing._cache_set"), \
             patch("gateway.agents.routing.run_planner", return_value=MOCK_LLM_RESULT.copy()), \
             patch("gateway.agents.routing.choose_model", return_value="openai/gpt-4o-mini"):

            result = run_planner_routed(
                intent="meal_planning",
                user_prompt="Plan a quick dinner",
                system="You are a meal planner.",
                user_id=1,
                max_tokens=200,
            )

        assert "text" in result
        assert "usage" in result
        assert "cost_usd" in result
        assert "meta" in result
        assert result["meta"]["routed_model"] == "openai/gpt-4o-mini"
        assert result["meta"]["cache_hit"] is False

    def test_handles_empty_profile_gracefully(self):
        """run_planner_routed works with minimal arguments."""
        with patch("gateway.agents.routing._cache_get", return_value=None), \
             patch("gateway.agents.routing._cache_set"), \
             patch("gateway.agents.routing.run_planner", return_value=MOCK_LLM_RESULT.copy()), \
             patch("gateway.agents.routing.choose_model", return_value="openai/gpt-4o-mini"):

            result = run_planner_routed(
                intent="generic",
                user_prompt="Hello",
                system="You help parents.",
                user_id=99,
            )

        assert result["usage"]["total_tokens"] == 80
        assert result["cost_usd"] == pytest.approx(0.0003)

    def test_cache_hit_returns_zero_cost(self):
        """When cache hits, cost_usd should be 0.0."""
        cached = {
            "text": "cached result",
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            "cost_usd": 0.001,
            "meta": {},
        }

        with patch("gateway.agents.routing._cache_get", return_value=cached):
            result = run_planner_routed(
                intent="routines",
                user_prompt="bedtime routine",
                system="routine planner",
                user_id=1,
            )

        assert result["cost_usd"] == 0.0
        assert result["meta"]["cache_hit"] is True


class TestRunSynthesisRouted:
    """Tests for run_synthesis_routed."""

    def test_returns_valid_response_with_metadata(self):
        """run_synthesis_routed returns text, usage, cost_usd, and meta with model info."""
        synth_result = {
            "text": "Here is your meal plan for the week...",
            "usage": {"input_tokens": 200, "output_tokens": 150, "total_tokens": 350},
            "cost_usd": 0.002,
        }

        with patch("gateway.agents.routing._cache_get", return_value=None), \
             patch("gateway.agents.routing._cache_set"), \
             patch("gateway.agents.routing.run_synthesis", return_value=synth_result.copy()), \
             patch("gateway.agents.routing.choose_model", return_value="openai/gpt-4o"):

            result = run_synthesis_routed(
                intent="meal_planning",
                user_prompt="Generate a meal plan with Italian dishes",
                system="You are a meal planner.",
                user_id=1,
            )

        assert result["text"] == "Here is your meal plan for the week..."
        assert result["meta"]["routed_model"] == "openai/gpt-4o"
        assert result["meta"]["cache_hit"] is False
        assert result["meta"]["cache_step"] == "synthesis"

    def test_handles_empty_profile_gracefully(self):
        """Synthesis works with minimal user prompt."""
        synth_result = {
            "text": "General parenting advice.",
            "usage": {"input_tokens": 20, "output_tokens": 15, "total_tokens": 35},
            "cost_usd": 0.0001,
        }

        with patch("gateway.agents.routing._cache_get", return_value=None), \
             patch("gateway.agents.routing._cache_set"), \
             patch("gateway.agents.routing.run_synthesis", return_value=synth_result.copy()), \
             patch("gateway.agents.routing.choose_model", return_value="openai/gpt-4o-mini"):

            result = run_synthesis_routed(
                intent="generic",
                user_prompt="Hi",
                system="Parenting assistant",
                user_id=1,
            )

        assert result["usage"]["total_tokens"] == 35
        assert result["cost_usd"] == pytest.approx(0.0001)

    def test_synthesis_cache_hit_returns_zero_cost(self):
        """Cached synthesis results return cost 0.0."""
        cached = {
            "text": "cached synthesis",
            "usage": {"input_tokens": 100, "output_tokens": 80, "total_tokens": 180},
            "cost_usd": 0.005,
            "meta": {},
        }

        with patch("gateway.agents.routing._cache_get", return_value=cached):
            result = run_synthesis_routed(
                intent="routines",
                user_prompt="morning routine",
                system="routine builder",
                user_id=2,
            )

        assert result["cost_usd"] == 0.0
        assert result["meta"]["cache_hit"] is True


class TestCacheHelpers:
    """Tests for cache key and should_cache helpers."""

    def test_cache_key_deterministic(self):
        """Same inputs produce the same cache key."""
        k1 = _cache_key("planner", "meals", "plan dinner")
        k2 = _cache_key("planner", "meals", "plan dinner")
        assert k1 == k2

    def test_cache_key_varies_by_step(self):
        """Different steps produce different cache keys."""
        k1 = _cache_key("planner", "meals", "plan dinner")
        k2 = _cache_key("synthesis", "meals", "plan dinner")
        assert k1 != k2

    def test_should_cache_disabled_by_default(self):
        """Caching is off when CACHE_ENABLE is not set."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("CACHE_ENABLE", None)
            assert _should_cache("short prompt") is False

    def test_should_cache_respects_max_chars(self):
        """Long prompts should not be cached."""
        with patch.dict(os.environ, {"CACHE_ENABLE": "true", "CACHE_MAX_PROMPT_CHARS": "50"}):
            assert _should_cache("x" * 51) is False
            assert _should_cache("x" * 49) is True

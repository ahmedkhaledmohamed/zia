"""
Tests for gateway.agents.routing module.

Validates model selection (choose_model), run_planner_routed,
run_synthesis_routed, cache key generation, and cache behavior.
"""
import json
import os
from unittest.mock import MagicMock, patch

import pytest

from gateway.agents import routing
from gateway.agents.routing import (
    _cache_key,
    _should_cache,
    choose_model,
    run_planner_routed,
    run_synthesis_routed,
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

    def test_family_planner_ignores_legacy_complexity_override(self):
        """Family planning uses its explicit policy at every prompt length."""
        long_prompt = "x" * 300
        with patch.dict(os.environ, {
            "ROUTING_CHEAP_MODEL": "openai/gpt-4o-mini",
            "ROUTING_EXPENSIVE_MODEL": "openai/gpt-4o",
            "ROUTING_PLANNER_CHEAP_THRESHOLD_CHARS": "220",
        }):
            model = choose_model("planner", "routines", long_prompt)
            assert model == "together/Qwen/Qwen3.5-9B"

    def test_family_synthesis_ignores_legacy_complexity_override(self):
        """Legacy synthesis thresholds cannot switch a migrated data destination."""
        # 170 chars: above default synth threshold (160) -> expensive
        prompt = "x" * 170
        with patch.dict(os.environ, {
            "ROUTING_CHEAP_MODEL": "openai/gpt-4o-mini",
            "ROUTING_EXPENSIVE_MODEL": "openai/gpt-4o",
            "ROUTING_SYNTH_CHEAP_THRESHOLD_CHARS": "160",
        }):
            model = choose_model("synthesis", "generic", prompt)
            assert model == "together/Qwen/Qwen3.5-9B"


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
        k1 = _cache_key("planner", "meals", "plan dinner", user_id=1, system="context", model="model", max_tokens=200)
        k2 = _cache_key("planner", "meals", "plan dinner", user_id=1, system="context", model="model", max_tokens=200)
        assert k1 == k2

    def test_cache_key_varies_by_step(self):
        """Different steps produce different cache keys."""
        k1 = _cache_key("planner", "meals", "plan dinner", user_id=1, system="context", model="model", max_tokens=200)
        k2 = _cache_key("synthesis", "meals", "plan dinner", user_id=1, system="context", model="model", max_tokens=200)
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


@pytest.fixture
def scoped_cache(monkeypatch):
    values = {}
    redis = MagicMock()
    redis.get.side_effect = values.get
    redis.setex.side_effect = lambda key, ttl, value: values.__setitem__(key, value)
    monkeypatch.setattr(routing, "_redis", lambda: redis)
    monkeypatch.setenv("CACHE_ENABLE", "true")
    monkeypatch.setenv("ROUTING_CHEAP_MODEL", "together/model-a")
    model = MagicMock(side_effect=lambda selected, system, prompt, **kwargs:
        {"text": system, "usage": {"total_tokens": 20}, "cost_usd": .001})
    monkeypatch.setattr(routing, "run_planner", model)
    monkeypatch.setattr(routing, "run_synthesis", model)
    return values, model


@pytest.mark.parametrize("operation", [run_planner_routed, run_synthesis_routed])
def test_cache_reuses_only_same_account_context_model_and_token_limit(scoped_cache, monkeypatch, operation):
    _, model = scoped_cache
    args = {"intent": "health", "user_prompt": "Help us", "system": "Household one context",
            "user_id": 1, "max_tokens": 200}
    first = operation(**args)
    repeated = operation(**args)
    assert first["text"] == repeated["text"]
    assert repeated["meta"]["cache_hit"] is True
    assert repeated["usage"]["total_tokens"] == 0
    assert repeated["cost_usd"] == 0
    assert model.call_count == 1
    operation(**{**args, "user_id": 2})
    operation(**{**args, "system": "Changed household context"})
    operation(**{**args, "max_tokens": 100})
    monkeypatch.setenv("ROUTING_CHEAP_MODEL", "together/model-b")
    operation(**args)
    assert model.call_count == 5


def test_wrong_owner_envelope_cannot_be_replayed_even_under_same_key(scoped_cache):
    values, model = scoped_cache
    args = {"intent": "routines", "user_prompt": "Help us", "system": "Context", "user_id": 1}
    run_planner_routed(**args)
    key = next(iter(values))
    payload = json.loads(values[key]); payload["_cache_user_id"] = 2
    payload["text"] = "Another account's private output"
    values[key] = json.dumps(payload)
    result = run_planner_routed(**args)
    assert result["text"] == "Context"
    assert result["meta"]["cache_hit"] is False
    assert model.call_count == 2


@pytest.mark.asyncio
async def test_streaming_obeys_same_cache_ownership(scoped_cache, monkeypatch):
    values, _ = scoped_cache
    args = {"intent": "routines", "user_prompt": "Help us", "system": "Account one output",
            "user_id": 1, "max_tokens": 800}
    run_synthesis_routed(**args)
    calls = []

    async def stream(*args, **kwargs):
        calls.append(args)
        yield ("Account two output", None)
        yield ("", {"input_tokens": 2, "output_tokens": 3, "total_tokens": 5})

    from gateway.agents import llm_runtime
    monkeypatch.setattr(llm_runtime, "stream_llm_chat", stream)
    same = await routing.stream_synthesis_routed(**args)
    assert same["text"] == "Account one output"
    assert calls == []
    other = await routing.stream_synthesis_routed(**{**args, "user_id": 2})
    assert other["text"] == "Account two output"
    assert len(calls) == 1
    assert len(values) == 2

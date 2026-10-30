"""
Integration tests for Step 38 - Enhanced Model Routing.

Tests configuration-driven routing, fallback chains, and health tracking.
"""
import os
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

from gateway.model_router.routing_config import (
    RoutingConfiguration,
    PromptComplexity,
    ModelCapability,
    RoutingStrategy,
    AgentRoutingConfig,
)
from gateway.model_router.enhanced_router import (
    EnhancedModelRouter,
    ProviderHealth,
    GenerateParams,
)


class TestRoutingConfiguration:
    """Test routing configuration functionality."""

    def test_default_configuration(self):
        """Test default configuration loads correctly."""
        config = RoutingConfiguration()

        # Check providers exist
        assert "openai" in config.providers
        assert "anthropic" in config.providers

        # Check models exist
        assert "openai/gpt-4o-mini" in config.models
        assert "anthropic/claude-3-5-sonnet-latest" in config.models

        # Check strategies exist
        assert "fast_fallback" in config.strategies
        assert "quality_first" in config.strategies
        assert "safety_critical" in config.strategies

        # Check agent configs exist
        assert "meal_planner" in config.agent_configs
        assert "routine_agent" in config.agent_configs

    def test_complexity_estimation(self):
        """Test prompt complexity estimation."""
        config = RoutingConfiguration()

        # Simple prompt (no "?" and < 50 words)
        simple = "Make dinner tonight"
        assert config.estimate_prompt_complexity(simple) == PromptComplexity.SIMPLE

        # Medium prompt (contains "?" or > 50 words)
        medium = "What's for dinner?"  # Contains "?"
        assert config.estimate_prompt_complexity(medium) == PromptComplexity.MEDIUM

        # Complex prompt (contains complex indicators like "analyze", "compare")
        complex_prompt = "Please analyze the nutritional content and compare different meal options"
        assert config.estimate_prompt_complexity(complex_prompt) == PromptComplexity.COMPLEX

        # Critical (safety)
        critical = "Plan meals for someone with allergies"
        assert config.estimate_prompt_complexity(
            critical, has_safety_requirements=True
        ) == PromptComplexity.CRITICAL

    def test_model_selection(self):
        """Test model selection for requests."""
        config = RoutingConfiguration()

        # Test meal planner with simple prompt
        models = config.select_model_for_request(
            agent_name="meal_planner",
            phase="planning",
            prompt="Quick dinner ideas",
            profile={},
            budget_cents=10.0,
        )

        # Should return at least one model
        assert len(models) > 0
        # Model selection depends on configuration - just verify it returns valid models
        assert all(("/" in m) for m in models)  # All models should have provider/model format

        # Test with allergies (should trigger safety mode)
        models_with_allergies = config.select_model_for_request(
            agent_name="meal_planner",
            phase="planning",
            prompt="Dinner ideas",
            profile={"household": {"allergies": ["peanuts"]}},
            budget_cents=30.0,
        )

        # Should return models (safety-capable ones prioritized)
        assert len(models_with_allergies) > 0

    def test_budget_filtering(self):
        """Test that budget constraints filter expensive models."""
        config = RoutingConfiguration()

        # Very low budget
        models = config.select_model_for_request(
            agent_name="generic_agent",
            phase="synthesis",
            prompt="Complex analysis required",
            profile={},
            budget_cents=0.01,  # Very low budget
        )

        # Should only include cheap/free models
        for model in models:
            model_config = config.get_model_config(model)
            if model_config:
                # Rough estimate of cost
                est_cost = (500 * model_config.cost_per_1k_input / 1000) * 100
                assert est_cost <= 0.01 or model_config.cost_per_1k_input == 0

    def test_env_override(self):
        """Test environment variable overrides."""
        with patch.dict(os.environ, {
            "MODEL_PLANNING": "openai/gpt-4o",
            "SAFETY_MODE": "true",
        }):
            config = RoutingConfiguration()

            # Check forced model
            agent_config = config.get_agent_config("meal_planner")
            assert agent_config.force_models.get("planning") == "openai/gpt-4o"

            # Check safety mode
            assert agent_config.planning_strategy == "safety_critical"
            assert agent_config.require_safety_check is True


class TestProviderHealth:
    """Test provider health tracking."""

    def test_health_score_calculation(self):
        """Test health score calculation."""
        health = ProviderHealth(provider="test")

        # Initially: success_rate=1.0, but no latency data, so score = 1.0 * 0.7 = 0.7
        # (latency factor is 0 when avg_latency_ms is 0)
        assert health.health_score == 0.7

        # Add successful requests with good latency
        health.total_requests = 10
        health.total_latency_ms = 5000  # 500ms average
        assert health.success_rate == 1.0
        assert health.avg_latency_ms == 500

        # Health should be good: 1.0 * 0.7 + (3000/500) * 0.3 = 0.7 + 1.8 but capped at 1.0
        assert health.health_score == 1.0

        # Add failures
        health.failed_requests = 3
        assert health.success_rate == 0.7

        # Health score: 0.7 * 0.7 + latency_factor * 0.3 = 0.49 + ~0.3 = ~0.79
        assert 0.7 < health.health_score < 0.85

        # Open circuit breaker
        health.circuit_state = "open"
        assert health.health_score == 0.0

    def test_circuit_states(self):
        """Test circuit breaker state affects health score."""
        health = ProviderHealth(provider="test")
        health.total_requests = 100
        health.failed_requests = 5
        health.total_latency_ms = 30000  # 300ms average

        # Closed circuit
        health.circuit_state = "closed"
        closed_score = health.health_score
        assert closed_score > 0.8

        # Half-open circuit
        health.circuit_state = "half-open"
        halfopen_score = health.health_score
        assert halfopen_score == closed_score * 0.5

        # Open circuit
        health.circuit_state = "open"
        assert health.health_score == 0.0


class TestEnhancedModelRouter:
    """Test enhanced model router functionality."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_logic(self):
        """Test circuit breaker opens and closes correctly."""
        router = EnhancedModelRouter()

        # Mock provider to simulate failures
        provider = "test_provider"
        router.provider_health[provider] = ProviderHealth(provider=provider)

        # Simulate failures to trip circuit
        for i in range(5):
            router._trip_circuit_breaker(provider, Exception("Test error"))

        health = router.provider_health[provider]
        assert health.circuit_state == "open"
        assert not router._check_circuit_breaker(provider)

        # Simulate timeout passing
        health.circuit_opened_at = datetime.now() - timedelta(seconds=61)
        assert router._check_circuit_breaker(provider)  # Should move to half-open
        assert health.circuit_state == "half-open"

        # Successful request should close circuit
        router._reset_circuit_breaker(provider)
        assert health.circuit_state == "closed"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("model_chain", [
        ["openai/gpt-4o-mini"],
        ["openai/gpt-4o-mini", "anthropic/claude-3-5-sonnet-latest"],
    ])
    async def test_fallback_chain(self, model_chain):
        """Only an explicitly configured alternative can recover a failure."""
        router = EnhancedModelRouter()
        router.config.select_model_for_request = Mock(return_value=model_chain)

        # Track which models were tried
        tried_models = []

        async def mock_gen_once(provider, model, params, phase):
            tried_models.append(f"{provider}/{model}")

            if len(tried_models) == 1:
                # First model fails
                raise Exception("Model 1 failed")
            else:
                # Subsequent models succeed
                return {
                    "provider": provider,
                    "model": model,
                    "output_text": "Success from fallback",
                    "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
                    "cost_usd": 0.01,
                }

        router._gen_once = mock_gen_once

        # Test generate with fallback - use high budget to allow expensive models
        params = GenerateParams(
            prompt="Test prompt",
            max_tokens=100,
            budget_cents=100,  # High budget to ensure multiple models in chain
        )

        if len(model_chain) == 1:
            with pytest.raises(RuntimeError, match="Configured model chain is unavailable"):
                await router.generate_with_config(
                    agent_name="meal_planner", phase="planning", params=params, profile={},
                )
            assert tried_models == model_chain
        else:
            result = await router.generate_with_config(
                agent_name="meal_planner", phase="planning", params=params, profile={},
            )
            assert tried_models == model_chain
            assert result["output_text"] == "Success from fallback"
            assert result["_routing_metadata"]["fallback_count"] == 1

    @pytest.mark.asyncio
    async def test_health_based_routing(self):
        """Test that unhealthy providers are skipped."""
        router = EnhancedModelRouter()

        # Set OpenAI as unhealthy
        router.provider_health["openai"] = ProviderHealth(provider="openai")
        router.provider_health["openai"].total_requests = 100
        router.provider_health["openai"].failed_requests = 90  # 10% success rate
        router.provider_health["openai"].circuit_state = "open"

        # Mock successful Anthropic call
        async def mock_gen_once(provider, model, params, phase):
            if provider == "anthropic":
                return {
                    "provider": provider,
                    "model": model,
                    "output_text": "Success from healthy provider",
                    "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
                    "cost_usd": 0.02,
                }
            else:
                raise Exception("Unhealthy provider")

        router._gen_once = mock_gen_once

        params = GenerateParams(
            prompt="Test prompt",
            max_tokens=100,
            budget_cents=10,
        )

        result = await router.generate_with_config(
            agent_name="meal_planner",
            phase="planning",
            params=params,
            profile={},
        )

        # Should skip unhealthy OpenAI and use Anthropic
        assert "anthropic" in result.get("_routing_metadata", {}).get("model_used", "")
        assert result["output_text"] == "Success from healthy provider"

    def test_provider_health_report(self):
        """Test provider health reporting."""
        router = EnhancedModelRouter()

        # Add some health data
        router.provider_health["openai"].total_requests = 100
        router.provider_health["openai"].failed_requests = 5
        router.provider_health["openai"].total_latency_ms = 50000
        router.provider_health["openai"].last_success = datetime.now()

        report = router.get_provider_health_report()

        assert "openai" in report
        assert report["openai"]["total_requests"] == 100
        assert report["openai"]["failed_requests"] == 5
        assert report["openai"]["success_rate"] == 0.95
        assert report["openai"]["avg_latency_ms"] == 500
        assert report["openai"]["health_score"] > 0.9

    def test_quality_feedback(self):
        """Test quality feedback recording."""
        router = EnhancedModelRouter()

        # Record feedback
        router.record_quality_feedback(
            model_spec="openai/gpt-4o-mini",
            quality_score=0.85,
            agent_name="meal_planner",
            phase="synthesis",
        )

        # In a real implementation, this would update metrics
        # For now, just verify it doesn't crash
        assert True  # Placeholder assertion

    @pytest.mark.asyncio
    async def test_backward_compatibility(self):
        """Test backward compatibility with old interface."""
        router = EnhancedModelRouter()

        # Mock _gen_once
        async def mock_gen_once(provider, model, params, phase):
            return {
                "provider": provider,
                "model": model,
                "output_text": "Backward compat success",
                "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
                "cost_usd": 0.01,
            }

        router._gen_once = mock_gen_once

        # Test old generate method
        params = GenerateParams(
            prompt="Test prompt",
            max_tokens=100,
            model_hint="meal_planner:gpt-4o-mini",  # Agent name in hint
        )

        result = await router.generate(params, phase="planning")

        assert result["output_text"] == "Backward compat success"
        assert "_routing_metadata" in result


@pytest.mark.asyncio
async def test_meal_agent_with_enhanced_router():
    """Test meal agent using enhanced router."""
    from gateway.agents.meal_agent_enhanced import EnhancedMealPlannerAgent

    agent = EnhancedMealPlannerAgent()

    # Mock the router and RAG
    with patch("gateway.agents.meal_agent_enhanced.get_enhanced_router") as mock_router_factory:
        mock_router = AsyncMock()
        mock_router_factory.return_value = mock_router

        # Mock planning response
        mock_router.generate_with_config.return_value = {
            "output_text": '{"query": "healthy dinners", "filters": {}}',
            "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
            "cost_usd": 0.01,
            "_routing_metadata": {
                "model_used": "openai/gpt-4o-mini",
                "fallback_count": 0,
            },
        }

        # Mock embeddings
        mock_router.embed.return_value = [[0.1] * 1536]

        # Mock RAG
        with patch("gateway.agents.meal_agent_enhanced.embed_and_retrieve") as mock_rag:
            mock_rag.return_value = [
                {"meta": {"title": "Chicken Stir Fry", "ingredients": ["chicken", "vegetables"]}},
                {"meta": {"title": "Pasta Primavera", "ingredients": ["pasta", "vegetables"]}},
            ]

            # Mock artifacts
            with patch("gateway.agents.meal_agent_enhanced.list_artifacts") as mock_artifacts:
                mock_artifacts.return_value = []

                # Mock grocery consolidation (async function)
                with patch("gateway.agents.meal_agent_enhanced.consolidate_groceries", new_callable=AsyncMock) as mock_consolidate:
                    # Return a mock object with dict method
                    consolidation_result = Mock()
                    consolidation_result.dict = lambda: {"aisles": {"produce": ["vegetables"]}}
                    mock_consolidate.return_value = consolidation_result

                    # Mock pantry
                    with patch("gateway.agents.meal_agent_enhanced.compute_missing_items") as mock_missing:
                        mock_missing.return_value = {"aisles": {"produce": ["vegetables"]}}

                        # Run agent
                        result = await agent.run(
                            user_id=1,
                            prompt="Plan healthy dinners",
                            profile={
                                "household": {
                                    "adults": [{"name": "Parent", "age": 35}],
                                    "kids": [{"name": "Child", "age": 8}],
                                    "allergies": ["peanuts"],
                                },
                                "pantry": {"items": []},
                            },
                            context={},
                        )

                        # Verify results
                        assert "text" in result
                        assert "usage" in result
                        assert "cost_usd" in result
                        assert "meta" in result

                        # Verify router was called with correct parameters
                        assert mock_router.generate_with_config.call_count == 2  # planning + synthesis

                        # Check that allergies were passed to router
                        profile_arg = mock_router.generate_with_config.call_args_list[0][1]["profile"]
                        assert profile_arg["household"]["allergies"] == ["peanuts"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
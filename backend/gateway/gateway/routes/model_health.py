"""
Model health and metrics endpoints for Step 38.

Provides visibility into model routing, provider health, and usage metrics.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from gateway.auth.dependencies import get_current_user
from gateway.model_router.enhanced_router import get_enhanced_router
from gateway.model_router.routing_config import get_routing_config
from gateway.observability.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/v1/admin", tags=["Admin"])

# Admin user IDs (should be in environment variable in production)
ADMIN_USER_IDS = {1, 2}  # Replace with actual admin IDs


def require_admin(user_id: int = Depends(get_current_user)) -> int:
    """Require admin access for endpoints."""
    if user_id not in ADMIN_USER_IDS:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user_id


@router.get("/model_health")
async def get_model_health(
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Get provider health status.

    Returns:
        Provider health metrics including:
        - Health scores
        - Success rates
        - Average latencies
        - Circuit breaker states
    """
    try:
        router_instance = get_enhanced_router()
        health_report = router_instance.get_provider_health_report()

        return JSONResponse(
            content=health_report,
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error getting model health: {e}")
        raise HTTPException(status_code=500, detail="Failed to get health metrics")


@router.get("/model_usage")
async def get_model_usage(
    hours: int = Query(default=24, description="Hours to look back"),
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Get model usage statistics.

    Args:
        hours: Number of hours to look back (default: 24)

    Returns:
        Model usage metrics including:
        - Request counts by model
        - Token usage
        - Cost breakdown
        - Fallback statistics
    """
    try:
        router_instance = get_enhanced_router()
        since = datetime.now() - timedelta(hours=hours)
        usage_report = router_instance.get_model_usage_report(since=since)

        return JSONResponse(
            content=usage_report,
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error getting model usage: {e}")
        raise HTTPException(status_code=500, detail="Failed to get usage metrics")


@router.get("/routing_config")
async def get_routing_configuration(
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Get current routing configuration.

    Returns:
        Active routing configuration including:
        - Agent strategies
        - Model chains
        - Budget limits
        - Complexity thresholds
    """
    try:
        config = get_routing_config()

        # Convert configuration to dict
        config_data = {
            "strategies": {},
            "agent_configs": {},
            "models": {},
            "providers": {}
        }

        # Add strategies
        for name, strategy in config.strategies.items():
            config_data["strategies"][name] = {
                "description": strategy.description,
                "complexity_thresholds": {
                    k.value: v for k, v in strategy.complexity_thresholds.items()
                },
                "fallback_chains": strategy.fallback_chains,
                "max_cost_per_request": strategy.max_cost_per_request,
                "min_quality_score": strategy.min_quality_score
            }

        # Add agent configs
        for name, agent_config in config.agent_configs.items():
            config_data["agent_configs"][name] = {
                "planning_strategy": agent_config.planning_strategy,
                "synthesis_strategy": agent_config.synthesis_strategy,
                "require_safety_check": agent_config.require_safety_check,
                "force_models": agent_config.force_models
            }

        # Add model info
        for name, model in config.models.items():
            config_data["models"][name] = {
                "display_name": model.display_name,
                "capabilities": [c.value for c in model.capabilities],
                "cost_per_1k_input": model.cost_per_1k_input,
                "cost_per_1k_output": model.cost_per_1k_output,
                "avg_latency_ms": model.avg_latency_ms,
                "quality_score": model.quality_score,
                "context_window": model.context_window
            }

        # Add provider info
        for name, provider in config.providers.items():
            config_data["providers"][name] = {
                "models": provider.models,
                "capabilities": [c.value for c in provider.capabilities],
                "rate_limit_rpm": provider.rate_limit_rpm
            }

        return JSONResponse(
            content=config_data,
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error getting routing config: {e}")
        raise HTTPException(status_code=500, detail="Failed to get configuration")


@router.post("/routing_config/reload")
async def reload_routing_configuration(
    config_path: Optional[str] = None,
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Reload routing configuration.

    Args:
        config_path: Optional path to new config file

    Returns:
        Success status
    """
    try:
        from gateway.model_router.routing_config import reload_routing_config

        new_config = reload_routing_config(config_path)

        logger.info(f"Routing configuration reloaded by user {user_id}")

        return JSONResponse(
            content={"success": True, "message": "Configuration reloaded"},
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error reloading config: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to reload: {str(e)}")


@router.get("/metrics")
async def get_metrics(
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Get detailed metrics for monitoring dashboard.

    Returns:
        Comprehensive metrics including:
        - Recent requests with routing details
        - Error log
        - Model performance stats
    """
    try:
        # In production, this would query Prometheus or a metrics database
        # For now, return mock data structure
        metrics = {
            "models": {
                "openai/gpt-4o-mini": {
                    "count": 150,
                    "avg_cost_usd": 0.002,
                    "avg_tokens": 500,
                    "avg_latency_ms": 800
                },
                "anthropic/claude-3-5-sonnet-latest": {
                    "count": 45,
                    "avg_cost_usd": 0.015,
                    "avg_tokens": 600,
                    "avg_latency_ms": 1200
                }
            },
            "recent_requests": [
                {
                    "timestamp": datetime.now().isoformat(),
                    "agent": "meal_planner",
                    "phase": "planning",
                    "model": "openai/gpt-4o-mini",
                    "complexity": "simple",
                    "latency_ms": 750,
                    "tokens": 450,
                    "cost_usd": 0.0018
                }
            ],
            "recent_errors": [],
            "fallback_stats": {
                "total_fallbacks": 12,
                "by_reason": {
                    "timeout": 5,
                    "rate_limit": 3,
                    "server_error": 2,
                    "circuit_breaker": 2
                }
            }
        }

        return JSONResponse(
            content=metrics,
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get metrics")


@router.post("/test_fallback")
async def test_fallback(
    force_provider_failure: Optional[str] = Query(
        None, description="Provider to simulate failure for"
    ),
    user_id: int = Depends(require_admin)
) -> JSONResponse:
    """
    Test fallback behavior by simulating failures.

    Args:
        force_provider_failure: Provider to fail (e.g., "openai", "anthropic")

    Returns:
        Test results showing fallback chain execution
    """
    try:
        from gateway.model_router.enhanced_router import GenerateParams

        router_instance = get_enhanced_router()

        # Temporarily trip circuit breaker for testing
        if force_provider_failure:
            health = router_instance.provider_health.get(force_provider_failure)
            if health:
                old_state = health.circuit_state
                health.circuit_state = "open"

        # Test with a simple request
        params = GenerateParams(
            prompt="Test fallback behavior",
            max_tokens=50,
            budget_cents=10
        )

        result = await router_instance.generate_with_config(
            agent_name="test_agent",
            phase="planning",
            params=params,
            profile={}
        )

        # Restore circuit state
        if force_provider_failure and health:
            health.circuit_state = old_state

        routing_metadata = result.get("_routing_metadata", {})

        return JSONResponse(
            content={
                "success": True,
                "model_used": routing_metadata.get("model_used"),
                "fallback_count": routing_metadata.get("fallback_count", 0),
                "model_chain": routing_metadata.get("model_chain", []),
                "provider_health": routing_metadata.get("provider_health")
            },
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error testing fallback: {e}")
        raise HTTPException(status_code=500, detail=f"Test failed: {str(e)}")
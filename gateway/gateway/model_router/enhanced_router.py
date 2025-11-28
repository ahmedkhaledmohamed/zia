"""
Enhanced model router with chain-based fallback and metrics (Step 38).

This module extends the basic router with:
- Configuration-driven model selection
- Provider health tracking
- Circuit breaker pattern
- Enhanced metrics and logging
"""
import os
import time
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field

from gateway.model_router.router import ModelRouter, GenerateParams
from gateway.model_router.routing_config import (
    get_routing_config,
    PromptComplexity,
    ModelCapability,
)
from gateway.observability.logging import get_logger
from gateway.observability.metrics import (
    Counter,
    Histogram,
    Gauge,
)

logger = get_logger(__name__)


# Additional metrics for Step 38
model_selection_total = Counter(
    "model_selection_total",
    "Total model selections",
    ["agent", "phase", "model", "complexity"],
)

model_fallback_total = Counter(
    "model_fallback_total",
    "Total fallback attempts",
    ["agent", "phase", "from_model", "to_model", "reason"],
)

provider_health_score = Gauge(
    "provider_health_score",
    "Provider health score (0-1)",
    ["provider"],
)

model_quality_score = Histogram(
    "model_quality_score",
    "Model quality scores from feedback",
    ["model"],
)

circuit_breaker_state = Gauge(
    "circuit_breaker_state",
    "Circuit breaker state (0=closed, 1=open, 2=half-open)",
    ["provider"],
)


@dataclass
class ProviderHealth:
    """Track health metrics for a provider."""
    provider: str
    total_requests: int = 0
    failed_requests: int = 0
    total_latency_ms: float = 0
    last_failure: Optional[datetime] = None
    last_success: Optional[datetime] = None
    circuit_state: str = "closed"  # closed, open, half-open
    circuit_failures: int = 0
    circuit_opened_at: Optional[datetime] = None
    error_types: Dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_requests == 0:
            return 1.0
        return 1.0 - (self.failed_requests / self.total_requests)

    @property
    def avg_latency_ms(self) -> float:
        """Calculate average latency."""
        if self.total_requests == 0:
            return 0
        return self.total_latency_ms / self.total_requests

    @property
    def health_score(self) -> float:
        """
        Calculate overall health score (0-1).
        Considers success rate, latency, and circuit state.
        """
        if self.circuit_state == "open":
            return 0.0

        score = self.success_rate * 0.7  # 70% weight on success

        # Latency penalty (if avg > 5000ms, reduce score)
        if self.avg_latency_ms > 0:
            latency_factor = min(1.0, 3000 / max(self.avg_latency_ms, 1))
            score += latency_factor * 0.3  # 30% weight on latency

        if self.circuit_state == "half-open":
            score *= 0.5  # Reduce score when recovering

        return min(1.0, max(0.0, score))


class EnhancedModelRouter(ModelRouter):
    """
    Enhanced router with configuration-driven selection and health tracking.
    """

    def __init__(self):
        """Initialize enhanced router."""
        super().__init__()
        self.config = get_routing_config()
        self.provider_health: Dict[str, ProviderHealth] = {}
        self._init_provider_health()

        # Circuit breaker settings
        self.circuit_failure_threshold = int(os.getenv("CIRCUIT_FAILURE_THRESHOLD", "5"))
        self.circuit_timeout_seconds = int(os.getenv("CIRCUIT_TIMEOUT_SECONDS", "60"))
        self.circuit_half_open_requests = int(os.getenv("CIRCUIT_HALF_OPEN_REQUESTS", "3"))

    def _init_provider_health(self):
        """Initialize health tracking for all providers."""
        for provider_name in self.config.providers:
            self.provider_health[provider_name] = ProviderHealth(provider=provider_name)

    def _update_health_metrics(self):
        """Update Prometheus metrics for provider health."""
        for provider, health in self.provider_health.items():
            provider_health_score.labels(provider=provider).set(health.health_score)

            # Map circuit state to numeric
            state_map = {"closed": 0, "open": 1, "half-open": 2}
            circuit_breaker_state.labels(provider=provider).set(
                state_map.get(health.circuit_state, 0)
            )

    def _check_circuit_breaker(self, provider: str) -> bool:
        """
        Check if circuit breaker allows request to provider.

        Returns:
            True if request is allowed, False if circuit is open
        """
        health = self.provider_health.get(provider)
        if not health:
            return True

        now = datetime.now()

        # Circuit is closed - normal operation
        if health.circuit_state == "closed":
            return True

        # Circuit is open - check if timeout has passed
        if health.circuit_state == "open":
            if health.circuit_opened_at and \
               (now - health.circuit_opened_at).seconds > self.circuit_timeout_seconds:
                # Move to half-open state
                health.circuit_state = "half-open"
                health.circuit_failures = 0
                logger.info(f"Circuit breaker for {provider} moved to half-open")
                return True
            return False  # Still in timeout

        # Circuit is half-open - allow limited requests
        if health.circuit_state == "half-open":
            return health.circuit_failures < self.circuit_half_open_requests

        return True

    def _trip_circuit_breaker(self, provider: str, error: Exception):
        """
        Handle circuit breaker logic on failure.
        """
        health = self.provider_health.get(provider)
        if not health:
            return

        health.circuit_failures += 1
        error_type = type(error).__name__
        health.error_types[error_type] += 1

        # Check if we should open the circuit
        if health.circuit_state == "closed":
            if health.circuit_failures >= self.circuit_failure_threshold:
                health.circuit_state = "open"
                health.circuit_opened_at = datetime.now()
                logger.warning(
                    f"Circuit breaker opened for {provider} after {health.circuit_failures} failures"
                )

        # If half-open and still failing, reopen
        elif health.circuit_state == "half-open":
            if health.circuit_failures >= self.circuit_half_open_requests:
                health.circuit_state = "open"
                health.circuit_opened_at = datetime.now()
                logger.warning(f"Circuit breaker reopened for {provider}")

    def _reset_circuit_breaker(self, provider: str):
        """Reset circuit breaker on successful request."""
        health = self.provider_health.get(provider)
        if not health:
            return

        if health.circuit_state == "half-open":
            # Successful request in half-open state - close circuit
            health.circuit_state = "closed"
            health.circuit_failures = 0
            logger.info(f"Circuit breaker for {provider} closed after successful request")
        elif health.circuit_state == "closed":
            # Reset failure count on success
            health.circuit_failures = 0

    async def generate_with_config(
        self,
        agent_name: str,
        phase: str,
        params: GenerateParams,
        profile: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Generate with configuration-driven model selection.

        Args:
            agent_name: Name of the calling agent
            phase: Request phase (planning/synthesis)
            params: Generation parameters
            profile: User profile for safety checks

        Returns:
            Generation result with metadata
        """
        profile = profile or {}

        # Get model chain from configuration
        model_chain = self.config.select_model_for_request(
            agent_name=agent_name,
            phase=phase,
            prompt=params.prompt,
            profile=profile,
            budget_cents=params.budget_cents,
        )

        # Estimate complexity for metrics
        has_allergies = bool(profile.get("household", {}).get("allergies"))
        complexity = self.config.estimate_prompt_complexity(
            params.prompt,
            has_allergies
        )

        # Try each model in the chain
        last_error = None
        fallback_count = 0

        for i, model_spec in enumerate(model_chain):
            provider, model = self._parse(model_spec)

            # Check circuit breaker
            if not self._check_circuit_breaker(provider):
                logger.info(f"Circuit breaker open for {provider}, skipping")
                last_error = Exception(f"Circuit breaker open for {provider}")
                if i > 0:
                    model_fallback_total.labels(
                        agent=agent_name,
                        phase=phase,
                        from_model=model_chain[i-1],
                        to_model=model_spec,
                        reason="circuit_breaker",
                    ).inc()
                continue

            # Check provider health score
            health = self.provider_health.get(provider, None)
            if health and health.health_score < 0.2 and i < len(model_chain) - 1:
                logger.info(f"Provider {provider} health score low ({health.health_score:.2f}), trying fallback")
                last_error = Exception(f"Provider health too low")
                if i > 0:
                    model_fallback_total.labels(
                        agent=agent_name,
                        phase=phase,
                        from_model=model_chain[i-1],
                        to_model=model_spec,
                        reason="health_score",
                    ).inc()
                continue

            try:
                # Track selection
                model_selection_total.labels(
                    agent=agent_name,
                    phase=phase,
                    model=model_spec,
                    complexity=complexity.value,
                ).inc()

                # Track attempt in health
                if health:
                    health.total_requests += 1

                # Generate with timeout
                start_time = time.perf_counter()
                result = await self._gen_once(provider, model, params, phase=phase)
                latency_ms = (time.perf_counter() - start_time) * 1000

                # Update health on success
                if health:
                    health.total_latency_ms += latency_ms
                    health.last_success = datetime.now()
                    self._reset_circuit_breaker(provider)

                # Add metadata
                result["_routing_metadata"] = {
                    "agent": agent_name,
                    "phase": phase,
                    "model_used": model_spec,
                    "complexity": complexity.value,
                    "fallback_count": fallback_count,
                    "model_chain": model_chain,
                    "latency_ms": round(latency_ms, 2),
                    "provider_health": health.health_score if health else 1.0,
                }

                # Update health metrics
                self._update_health_metrics()

                return result

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Model {model_spec} failed for {agent_name}/{phase}: {str(e)}"
                )

                # Update health on failure
                if health:
                    health.failed_requests += 1
                    health.last_failure = datetime.now()
                    self._trip_circuit_breaker(provider, e)

                # Track fallback if not last model
                if i < len(model_chain) - 1:
                    fallback_count += 1
                    model_fallback_total.labels(
                        agent=agent_name,
                        phase=phase,
                        from_model=model_spec,
                        to_model=model_chain[i + 1],
                        reason=type(e).__name__,
                    ).inc()

                # Update health metrics
                self._update_health_metrics()

                continue

        # All models failed
        logger.error(
            f"All models failed for {agent_name}/{phase}. "
            f"Chain: {model_chain}, Last error: {last_error}"
        )

        # Return stub response
        return {
            "provider": "stub",
            "model": "stub-fallback",
            "output_text": "(All models in chain failed. Please try again.)",
            "_routing_metadata": {
                "agent": agent_name,
                "phase": phase,
                "error": str(last_error) if last_error else "Unknown error",
                "complexity": complexity.value,
                "fallback_count": fallback_count,
                "model_chain": model_chain,
                "all_failed": True,
            },
        }

    async def generate(
        self,
        params: GenerateParams,
        phase: str = "planning",
        allowed_models: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Backward-compatible generate method.

        This maintains the existing interface while using enhanced routing
        for agents that haven't been updated yet.
        """
        # If model_hint contains agent name (e.g., "meal_planner:gpt-4o-mini")
        agent_name = "generic_agent"
        if params.model_hint and ":" in params.model_hint:
            agent_name, model_hint = params.model_hint.split(":", 1)
            params.model_hint = model_hint

        # Use configuration-driven routing
        return await self.generate_with_config(
            agent_name=agent_name,
            phase=phase,
            params=params,
            profile={},  # No profile for backward compat
        )

    def record_quality_feedback(
        self,
        model_spec: str,
        quality_score: float,
        agent_name: Optional[str] = None,
        phase: Optional[str] = None,
    ):
        """
        Record quality feedback for a model.

        Args:
            model_spec: Model identifier
            quality_score: Quality score (0-1)
            agent_name: Optional agent name
            phase: Optional phase
        """
        model_quality_score.labels(model=model_spec).observe(quality_score)

        logger.info(
            f"Quality feedback recorded: model={model_spec}, score={quality_score:.2f}, "
            f"agent={agent_name}, phase={phase}"
        )

        # TODO: Update model config with rolling average of quality scores
        # This could influence future model selection

    def get_provider_health_report(self) -> Dict[str, Any]:
        """
        Get health report for all providers.

        Returns:
            Dictionary with provider health metrics
        """
        report = {}
        for provider, health in self.provider_health.items():
            report[provider] = {
                "health_score": round(health.health_score, 3),
                "success_rate": round(health.success_rate, 3),
                "avg_latency_ms": round(health.avg_latency_ms, 2),
                "total_requests": health.total_requests,
                "failed_requests": health.failed_requests,
                "circuit_state": health.circuit_state,
                "last_failure": health.last_failure.isoformat() if health.last_failure else None,
                "last_success": health.last_success.isoformat() if health.last_success else None,
                "error_types": dict(health.error_types),
            }
        return report

    def get_model_usage_report(self, since: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get model usage report.

        Args:
            since: Optional datetime to filter from

        Returns:
            Dictionary with usage metrics
        """
        # This would query Prometheus or database for historical metrics
        # For now, return current session metrics
        return {
            "session_tokens": {
                "input": self.input_tokens,
                "output": self.output_tokens,
                "total": self.total_tokens,
            },
            "models_used": self.models_used,
            "provider_health": self.get_provider_health_report(),
        }


# Global enhanced router instance
_enhanced_router: Optional[EnhancedModelRouter] = None


def get_enhanced_router() -> EnhancedModelRouter:
    """Get or create the global enhanced router."""
    global _enhanced_router
    if _enhanced_router is None:
        _enhanced_router = EnhancedModelRouter()
    return _enhanced_router
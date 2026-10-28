"""
Model routing configuration for Step 38.

This module provides centralized configuration for model selection,
fallback chains, and per-agent routing strategies.
"""
from typing import Dict, List, Optional, Literal, Any
from pydantic import BaseModel, Field
from enum import Enum
import os
import json


class PromptComplexity(str, Enum):
    """Classification of prompt complexity for routing decisions."""
    SIMPLE = "simple"       # Basic requests, single task
    MEDIUM = "medium"       # Multi-step or moderate reasoning
    COMPLEX = "complex"     # Complex reasoning, multi-turn
    CRITICAL = "critical"   # Safety-critical (allergies, medical)


class ModelCapability(str, Enum):
    """Model capabilities for matching to tasks."""
    FAST = "fast"                   # Low latency, simple tasks
    BALANCED = "balanced"           # Good balance of speed/quality
    POWERFUL = "powerful"           # High reasoning capability
    CREATIVE = "creative"           # Good at creative generation
    STRUCTURED = "structured"       # Good at structured output
    SAFETY = "safety"              # Enhanced safety checking


class ProviderConfig(BaseModel):
    """Configuration for a model provider."""
    name: str                                   # Provider ID (openai, anthropic, hf)
    base_url: Optional[str] = None             # Override base URL
    api_key_env: str                           # Environment variable for API key
    models: List[str]                          # Available models
    capabilities: List[ModelCapability]        # Provider capabilities
    max_retries: int = 2                       # Max retry attempts
    timeout_seconds: int = 30                  # Request timeout
    rate_limit_rpm: Optional[int] = None       # Requests per minute limit
    health_check_interval: int = 300           # Health check interval in seconds


class ModelConfig(BaseModel):
    """Configuration for a specific model."""
    provider: str                              # Provider name
    model_id: str                              # Model identifier
    display_name: str                          # Human-readable name
    capabilities: List[ModelCapability]        # Model capabilities
    max_tokens: int                            # Max output tokens
    temperature_range: tuple[float, float] = (0.0, 2.0)
    cost_per_1k_input: float                   # Cost in USD per 1K input tokens
    cost_per_1k_output: float                  # Cost in USD per 1K output tokens
    avg_latency_ms: Optional[int] = None       # Average latency in ms
    quality_score: float = 0.5                 # Quality score 0-1
    supports_json: bool = False                # Supports JSON mode
    supports_tools: bool = False               # Supports function calling
    context_window: int = 4096                 # Context window size


class RoutingStrategy(BaseModel):
    """Routing strategy for an agent or intent."""
    name: str                                   # Strategy name
    description: str                            # Human-readable description

    # Primary selection criteria
    complexity_thresholds: Dict[PromptComplexity, List[str]]  # Models by complexity

    # Fallback chains by phase
    fallback_chains: Dict[str, List[str]] = Field(default_factory=dict)

    # Selection rules
    prefer_capabilities: List[ModelCapability] = Field(default_factory=list)
    avoid_models: List[str] = Field(default_factory=list)

    # Budget constraints
    max_cost_per_request: float = 0.10         # Max cost in USD
    max_tokens_per_request: int = 2000         # Max total tokens

    # Performance targets
    target_latency_ms: Optional[int] = None    # Target latency
    min_quality_score: float = 0.3             # Minimum quality score


class AgentRoutingConfig(BaseModel):
    """Per-agent routing configuration."""
    agent_name: str                             # Agent identifier
    planning_strategy: str                      # Strategy for planning phase
    synthesis_strategy: str                     # Strategy for synthesis phase
    rag_strategy: Optional[str] = None         # Strategy for RAG retrieval

    # Agent-specific overrides
    force_models: Dict[str, str] = Field(default_factory=dict)  # Phase -> model
    complexity_hints: Dict[str, PromptComplexity] = Field(default_factory=dict)

    # Safety settings
    require_safety_check: bool = False         # Require safety-capable model
    enable_caching: bool = True                # Enable response caching


class RoutingConfiguration:
    """Central routing configuration manager."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize routing configuration.

        Args:
            config_path: Path to JSON config file, or None to use defaults
        """
        self.providers: Dict[str, ProviderConfig] = {}
        self.models: Dict[str, ModelConfig] = {}
        self.strategies: Dict[str, RoutingStrategy] = {}
        self.agent_configs: Dict[str, AgentRoutingConfig] = {}

        # Load default configuration
        self._load_defaults()

        # Load custom configuration if provided
        if config_path and os.path.exists(config_path):
            self._load_from_file(config_path)

        # Override with environment variables
        self._apply_env_overrides()

    def _load_defaults(self):
        """Load default routing configuration."""

        # Default providers
        self.providers = {
            "openai": ProviderConfig(
                name="openai",
                api_key_env="OPENAI_API_KEY",
                models=["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
                capabilities=[ModelCapability.FAST, ModelCapability.BALANCED, ModelCapability.STRUCTURED],
                rate_limit_rpm=500,
            ),
            "anthropic": ProviderConfig(
                name="anthropic",
                api_key_env="ANTHROPIC_API_KEY",
                models=["claude-3-5-sonnet-latest", "claude-3-haiku-20240307"],
                capabilities=[ModelCapability.POWERFUL, ModelCapability.CREATIVE, ModelCapability.SAFETY],
                rate_limit_rpm=100,
            ),
            "hf": ProviderConfig(
                name="hf",
                api_key_env="HF_API_TOKEN",
                models=["meta-llama/Llama-3.2-3B-Instruct", "mistralai/Mixtral-8x7B-Instruct-v0.1"],
                capabilities=[ModelCapability.FAST],
                rate_limit_rpm=100,
            ),
            "together": ProviderConfig(
                name="together",
                api_key_env="TOGETHER_API_KEY",
                models=["meta-llama/Llama-3.2-3B-Instruct", "mistralai/Mixtral-8x7B-Instruct-v0.1"],
                capabilities=[ModelCapability.FAST, ModelCapability.BALANCED],
                rate_limit_rpm=200,
            ),
        }

        # Default models with accurate pricing (as of 2024)
        self.models = {
            "openai/gpt-4o-mini": ModelConfig(
                provider="openai",
                model_id="gpt-4o-mini",
                display_name="GPT-4o Mini",
                capabilities=[ModelCapability.FAST, ModelCapability.BALANCED],
                max_tokens=4096,
                cost_per_1k_input=0.00015,  # $0.15 per 1M
                cost_per_1k_output=0.00060,  # $0.60 per 1M
                avg_latency_ms=800,
                quality_score=0.7,
                supports_json=True,
                supports_tools=True,
                context_window=128000,
            ),
            "openai/gpt-4o": ModelConfig(
                provider="openai",
                model_id="gpt-4o",
                display_name="GPT-4o",
                capabilities=[ModelCapability.POWERFUL, ModelCapability.STRUCTURED],
                max_tokens=4096,
                cost_per_1k_input=0.00250,  # $2.50 per 1M
                cost_per_1k_output=0.01000,  # $10.00 per 1M
                avg_latency_ms=1500,
                quality_score=0.9,
                supports_json=True,
                supports_tools=True,
                context_window=128000,
            ),
            "anthropic/claude-3-5-sonnet-latest": ModelConfig(
                provider="anthropic",
                model_id="claude-3-5-sonnet-latest",
                display_name="Claude 3.5 Sonnet",
                capabilities=[ModelCapability.POWERFUL, ModelCapability.CREATIVE, ModelCapability.SAFETY],
                max_tokens=4096,
                cost_per_1k_input=0.00300,  # $3.00 per 1M
                cost_per_1k_output=0.01500,  # $15.00 per 1M
                avg_latency_ms=2000,
                quality_score=0.95,
                supports_json=False,
                supports_tools=True,
                context_window=200000,
            ),
            "anthropic/claude-3-haiku-20240307": ModelConfig(
                provider="anthropic",
                model_id="claude-3-haiku-20240307",
                display_name="Claude 3 Haiku",
                capabilities=[ModelCapability.FAST, ModelCapability.BALANCED],
                max_tokens=4096,
                cost_per_1k_input=0.00025,  # $0.25 per 1M
                cost_per_1k_output=0.00125,  # $1.25 per 1M
                avg_latency_ms=600,
                quality_score=0.6,
                supports_json=False,
                supports_tools=False,
                context_window=200000,
            ),
            "hf/meta-llama/Llama-3.2-3B-Instruct": ModelConfig(
                provider="hf",
                model_id="meta-llama/Llama-3.2-3B-Instruct",
                display_name="Llama 3.2 3B",
                capabilities=[ModelCapability.FAST],
                max_tokens=2048,
                cost_per_1k_input=0.0,  # Free tier
                cost_per_1k_output=0.0,
                avg_latency_ms=1200,
                quality_score=0.5,
                supports_json=False,
                supports_tools=False,
                context_window=8192,
            ),
        }

        # Default routing strategies
        self.strategies = {
            "fast_fallback": RoutingStrategy(
                name="fast_fallback",
                description="Prefer fast models with fallback to powerful",
                complexity_thresholds={
                    PromptComplexity.SIMPLE: ["openai/gpt-4o-mini", "anthropic/claude-3-haiku-20240307"],
                    PromptComplexity.MEDIUM: ["openai/gpt-4o-mini", "openai/gpt-4o"],
                    PromptComplexity.COMPLEX: ["openai/gpt-4o", "anthropic/claude-3-5-sonnet-latest"],
                    PromptComplexity.CRITICAL: ["anthropic/claude-3-5-sonnet-latest"],
                },
                fallback_chains={
                    "planning": ["openai/gpt-4o-mini", "anthropic/claude-3-haiku-20240307", "hf/meta-llama/Llama-3.2-3B-Instruct"],
                    "synthesis": ["openai/gpt-4o-mini", "openai/gpt-4o", "anthropic/claude-3-5-sonnet-latest"],
                },
                prefer_capabilities=[ModelCapability.FAST, ModelCapability.BALANCED],
                max_cost_per_request=0.05,
                target_latency_ms=2000,
            ),
            "quality_first": RoutingStrategy(
                name="quality_first",
                description="Prefer high-quality models for better results",
                complexity_thresholds={
                    PromptComplexity.SIMPLE: ["openai/gpt-4o", "openai/gpt-4o-mini"],
                    PromptComplexity.MEDIUM: ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o"],
                    PromptComplexity.COMPLEX: ["anthropic/claude-3-5-sonnet-latest"],
                    PromptComplexity.CRITICAL: ["anthropic/claude-3-5-sonnet-latest"],
                },
                fallback_chains={
                    "planning": ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o", "openai/gpt-4o-mini"],
                    "synthesis": ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o"],
                },
                prefer_capabilities=[ModelCapability.POWERFUL, ModelCapability.CREATIVE],
                max_cost_per_request=0.20,
                min_quality_score=0.7,
            ),
            "safety_critical": RoutingStrategy(
                name="safety_critical",
                description="For allergy and safety-critical requests",
                complexity_thresholds={
                    PromptComplexity.SIMPLE: ["anthropic/claude-3-5-sonnet-latest"],
                    PromptComplexity.MEDIUM: ["anthropic/claude-3-5-sonnet-latest"],
                    PromptComplexity.COMPLEX: ["anthropic/claude-3-5-sonnet-latest"],
                    PromptComplexity.CRITICAL: ["anthropic/claude-3-5-sonnet-latest"],
                },
                fallback_chains={
                    "planning": ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o"],
                    "synthesis": ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o"],
                },
                prefer_capabilities=[ModelCapability.SAFETY, ModelCapability.POWERFUL],
                avoid_models=["hf/meta-llama/Llama-3.2-3B-Instruct"],  # Avoid free-tier for safety
                max_cost_per_request=0.30,
                min_quality_score=0.8,
            ),
        }

        # Default agent configurations
        self.agent_configs = {
            "meal_planner": AgentRoutingConfig(
                agent_name="meal_planner",
                planning_strategy="fast_fallback",
                synthesis_strategy="fast_fallback",
                require_safety_check=True,  # Check for allergies
            ),
            "routine_agent": AgentRoutingConfig(
                agent_name="routine_agent",
                planning_strategy="fast_fallback",
                synthesis_strategy="quality_first",  # Better creative output
            ),
            "chores_agent": AgentRoutingConfig(
                agent_name="chores_agent",
                planning_strategy="fast_fallback",
                synthesis_strategy="fast_fallback",
            ),
            "generic_agent": AgentRoutingConfig(
                agent_name="generic_agent",
                planning_strategy="quality_first",
                synthesis_strategy="quality_first",
            ),
        }

    def _load_from_file(self, config_path: str):
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)

            # Load providers
            if "providers" in config:
                for name, provider_dict in config["providers"].items():
                    self.providers[name] = ProviderConfig(**provider_dict)

            # Load models
            if "models" in config:
                for name, model_dict in config["models"].items():
                    self.models[name] = ModelConfig(**model_dict)

            # Load strategies
            if "strategies" in config:
                for name, strategy_dict in config["strategies"].items():
                    self.strategies[name] = RoutingStrategy(**strategy_dict)

            # Load agent configs
            if "agent_configs" in config:
                for name, agent_dict in config["agent_configs"].items():
                    self.agent_configs[name] = AgentRoutingConfig(**agent_dict)

        except Exception as e:
            print(f"Warning: Failed to load routing config from {config_path}: {e}")

    def _apply_env_overrides(self):
        """Apply environment variable overrides."""

        # Override default models
        if default_planning := os.getenv("MODEL_PLANNING"):
            for agent_config in self.agent_configs.values():
                agent_config.force_models["planning"] = default_planning

        if default_synthesis := os.getenv("MODEL_SYNTHESIS"):
            for agent_config in self.agent_configs.values():
                agent_config.force_models["synthesis"] = default_synthesis

        # Override routing strategy
        if strategy := os.getenv("ROUTING_STRATEGY"):
            if strategy in self.strategies:
                for agent_config in self.agent_configs.values():
                    agent_config.planning_strategy = strategy
                    agent_config.synthesis_strategy = strategy

        # Safety mode override
        if os.getenv("SAFETY_MODE", "").lower() == "true":
            for agent_config in self.agent_configs.values():
                agent_config.planning_strategy = "safety_critical"
                agent_config.synthesis_strategy = "safety_critical"
                agent_config.require_safety_check = True

    def get_strategy(self, strategy_name: str) -> Optional[RoutingStrategy]:
        """Get routing strategy by name."""
        return self.strategies.get(strategy_name)

    def get_agent_config(self, agent_name: str) -> Optional[AgentRoutingConfig]:
        """Get agent-specific configuration."""
        return self.agent_configs.get(agent_name)

    def get_model_config(self, model_spec: str) -> Optional[ModelConfig]:
        """Get model configuration by spec (e.g., 'openai/gpt-4o-mini')."""
        return self.models.get(model_spec)

    def get_provider_config(self, provider_name: str) -> Optional[ProviderConfig]:
        """Get provider configuration."""
        return self.providers.get(provider_name)

    def estimate_prompt_complexity(
        self,
        prompt: str,
        has_safety_requirements: bool = False
    ) -> PromptComplexity:
        """
        Estimate prompt complexity based on heuristics.

        Args:
            prompt: The user prompt
            has_safety_requirements: Whether safety checks are needed

        Returns:
            Estimated complexity level
        """
        if has_safety_requirements:
            return PromptComplexity.CRITICAL

        prompt_lower = prompt.lower()
        word_count = len(prompt.split())

        # Check for complex indicators
        complex_indicators = [
            "analyze", "compare", "evaluate", "explain why",
            "pros and cons", "trade-offs", "comprehensive",
            "detailed", "in-depth", "step-by-step"
        ]

        if any(ind in prompt_lower for ind in complex_indicators):
            return PromptComplexity.COMPLEX

        # Check for medium complexity
        if word_count > 50 or "?" in prompt:
            return PromptComplexity.MEDIUM

        return PromptComplexity.SIMPLE

    def select_model_for_request(
        self,
        agent_name: str,
        phase: str,
        prompt: str,
        profile: Dict[str, Any],
        budget_cents: float = 10.0,
    ) -> List[str]:
        """
        Select model chain for a specific request.

        Args:
            agent_name: Name of the agent
            phase: Request phase (planning/synthesis)
            prompt: User prompt
            profile: User profile (for safety checks)
            budget_cents: Budget in cents

        Returns:
            Ordered list of model specs to try
        """
        # Get agent config
        agent_config = self.get_agent_config(agent_name)
        if not agent_config:
            # Fallback to default
            return ["openai/gpt-4o-mini", "anthropic/claude-3-haiku-20240307"]

        # Check for forced model
        if phase in agent_config.force_models:
            return [agent_config.force_models[phase]]

        # Get strategy
        strategy_name = (
            agent_config.planning_strategy if phase == "planning"
            else agent_config.synthesis_strategy
        )
        strategy = self.get_strategy(strategy_name)
        if not strategy:
            return ["openai/gpt-4o-mini"]

        # Check for safety requirements
        has_allergies = bool(profile.get("household", {}).get("allergies"))
        has_safety = agent_config.require_safety_check or has_allergies

        # Estimate complexity
        complexity = self.estimate_prompt_complexity(prompt, has_safety)

        # Get models by complexity
        primary_models = strategy.complexity_thresholds.get(
            complexity,
            strategy.fallback_chains.get(phase, [])
        )

        # Get fallback chain
        fallback_models = strategy.fallback_chains.get(phase, [])

        # Combine and deduplicate
        all_models = []
        seen = set()

        for model in primary_models + fallback_models:
            if model in seen:
                continue
            if model in strategy.avoid_models:
                continue

            # Check budget
            model_config = self.get_model_config(model)
            if model_config:
                # Estimate cost (rough)
                est_tokens = len(prompt) // 4 + 500
                est_cost = (
                    est_tokens * model_config.cost_per_1k_input / 1000 +
                    500 * model_config.cost_per_1k_output / 1000
                ) * 100  # Convert to cents

                if est_cost > budget_cents:
                    continue

            all_models.append(model)
            seen.add(model)

        return all_models if all_models else ["openai/gpt-4o-mini"]


# Global configuration instance
_routing_config: Optional[RoutingConfiguration] = None


def get_routing_config() -> RoutingConfiguration:
    """Get or create the global routing configuration."""
    global _routing_config
    if _routing_config is None:
        config_path = os.getenv("ROUTING_CONFIG_PATH")
        _routing_config = RoutingConfiguration(config_path)
    return _routing_config


def reload_routing_config(config_path: Optional[str] = None):
    """Reload the routing configuration."""
    global _routing_config
    _routing_config = RoutingConfiguration(config_path)
    return _routing_config
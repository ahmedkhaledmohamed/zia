"""
Abstract base class for all agents.

All agents must implement a run() method that takes:
- user_id: int
- prompt: str (user's natural language request)
- profile: dict (user's personalization data from /v1/memory/profile)
- context: dict (additional runtime context)

And returns:
{
    "text": str (natural language answer),
    "usage": {"input_tokens": int, "output_tokens": int, "total_tokens": int},
    "cost_usd": float,
    "meta": dict (agent-specific metadata)
}
"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    name: str = "base"

    @abstractmethod
    def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute the agent's logic.

        Args:
            user_id: User ID
            prompt: Natural language request
            profile: User profile from /v1/memory/profile
            context: Additional runtime context

        Returns:
            {
                "text": str,
                "usage": {"input_tokens": int, "output_tokens": int, "total_tokens": int},
                "cost_usd": float,
                "meta": dict
            }
        """
        raise NotImplementedError

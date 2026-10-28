"""
Agent orchestration system for the Parenting Assistant.

This package provides a multi-agent architecture for handling different types
of parenting requests through specialized agents.

Main components:
- ParentingOrchestrator: Main orchestration layer that routes requests
- MealPlannerAgent: Handles meal planning with RAG-powered recipe retrieval
- RoutineAgent: Handles daily routine planning (bedtime, morning, etc.)
- GenericParentingAgent: Handles general parenting questions and advice

Usage:
    from gateway.agents import ParentingOrchestrator

    orchestrator = ParentingOrchestrator(db_session)
    result = orchestrator.run(
        user_id=1,
        prompt="Help me plan dinners for next week",
        context={"mode": "meals"}
    )
"""

from gateway.agents.orchestrator import ParentingOrchestrator
from gateway.agents.meal_agent import MealPlannerAgent
from gateway.agents.routine_agent import RoutineAgent
from gateway.agents.generic_agent import GenericParentingAgent

__all__ = [
    "ParentingOrchestrator",
    "MealPlannerAgent",
    "RoutineAgent",
    "GenericParentingAgent",
]

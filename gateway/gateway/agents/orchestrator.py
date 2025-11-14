"""
ParentingOrchestrator - main orchestration layer for multi-agent system.

Routes user requests to specialized agents based on intent classification.
Manages user profile retrieval and aggregates results.
"""
import os
from typing import Dict, Any
from sqlalchemy.orm import Session

from gateway.agents.intent import classify_intent
from gateway.agents.meal_agent import MealPlannerAgent
from gateway.agents.routine_agent import RoutineAgent
from gateway.agents.generic_agent import GenericParentingAgent
from gateway.db.models import User, UserProfile


class ParentingOrchestrator:
    """
    Main orchestrator for the parenting assistant system.

    Responsibilities:
    1. Classify user intent
    2. Fetch user profile (personalization & memory)
    3. Route to appropriate specialized agent
    4. Return structured response
    """

    def __init__(self, db: Session):
        """
        Initialize orchestrator with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.agents = {
            "meal_planning": MealPlannerAgent(),
            "routines": RoutineAgent(),
            "generic": GenericParentingAgent(),
        }

    async def run(
        self,
        user_id: int,
        prompt: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute the orchestration workflow.

        Steps:
        1. Classify intent to determine which agent to use
        2. Fetch user profile from database
        3. Route to appropriate agent
        4. Return agent response

        Args:
            user_id: User ID
            prompt: User's natural language request
            context: Additional context (mode, etc.)

        Returns:
            {
                "text": str (agent's response),
                "usage": {...},
                "cost_usd": float,
                "meta": {
                    "intent": str,
                    "agent": str,
                    ...agent-specific metadata...
                }
            }
        """
        # Step 1: Classify intent
        intent = classify_intent(prompt, context)

        # Step 2: Fetch user profile
        profile = self._get_user_profile(user_id)

        # Step 3: Route to appropriate agent
        agent = self.agents.get(intent, self.agents["generic"])
        result = await agent.run(user_id, prompt, profile, context)

        # Step 4: Add orchestration metadata
        result["meta"]["intent"] = intent
        result["meta"]["agent"] = agent.name

        return result

    def _get_user_profile(self, user_id: int) -> Dict[str, Any]:
        """
        Fetch user profile from database.

        Returns profile data or empty defaults if not found.

        Args:
            user_id: User ID

        Returns:
            Profile dictionary with household, pantry, schedule, preferences
        """
        try:
            # Check if user exists
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return self._default_profile()

            # Check if profile exists
            profile = self.db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if not profile:
                return self._default_profile()

            # Return profile data
            return {
                "user_id": profile.user_id,
                "consent_ai": profile.consent_ai,
                "consent_analytics": profile.consent_analytics,
                "household": profile.household or {},
                "pantry": profile.pantry or {},
                "schedule": profile.schedule or {},
                "preferences": profile.preferences or {},
            }

        except Exception as e:
            # Fallback to default profile on error
            print(f"Error fetching profile for user {user_id}: {e}")
            return self._default_profile()

    @staticmethod
    def _default_profile() -> Dict[str, Any]:
        """Return default empty profile."""
        return {
            "user_id": None,
            "consent_ai": True,
            "consent_analytics": True,
            "household": {},
            "pantry": {},
            "schedule": {},
            "preferences": {},
        }

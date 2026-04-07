"""
ParentingOrchestrator - main orchestration layer for multi-agent system.

Routes user requests to specialized agents based on intent classification.
Manages user profile retrieval and aggregates results.
"""
import os
from typing import Dict, Any, AsyncGenerator, Tuple, Optional
from sqlalchemy.orm import Session

from gateway.agents.intent import classify_intent
from gateway.agents.meal_agent import MealPlannerAgent
from gateway.agents.routine_agent import RoutineAgent
from gateway.agents.chores_agent import ChoresAgent
from gateway.agents.generic_agent import GenericParentingAgent
from gateway.agents.briefing_agent import DailyBriefingAgent
from gateway.agents.activity_agent import ActivityAgent
from gateway.agents.school_agent import SchoolAgent
from gateway.agents.milestone_agent import MilestoneAgent
from gateway.agents.event_agent import EventAgent
from gateway.agents.travel_agent import TravelAgent
from gateway.db.models import User
from gateway.services.age_milestones import AgeMilestoneService
from gateway.services.seasonal_context import SeasonalContext
from sqlalchemy import text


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
            "chores": ChoresAgent(),
            "briefing": DailyBriefingAgent(),
            "activities": ActivityAgent(),
            "school": SchoolAgent(),
            "health": MilestoneAgent(),
            "events": EventAgent(),
            "travel": TravelAgent(),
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
        2. Extract user profile from context (or fetch if not present)
        3. Route to appropriate agent
        4. Return agent response

        Args:
            user_id: User ID
            prompt: User's natural language request
            context: Full context with profile, memories, domains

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

        # Step 2: Get user profile from context (Step 31: already includes normalized structure)
        # Fall back to fetching if not in context (for backwards compatibility)
        profile = context.get("profile", {})
        if not profile:
            profile = self._get_user_profile(user_id)

        # M8.1: Inject age-adaptive context into the prompt
        milestone_service = AgeMilestoneService()
        kids = (profile.get("household") or {}).get("kids") or []
        age_context = milestone_service.get_age_context_for_agent(kids, intent)
        if age_context:
            prompt = f"{prompt}\n\n{age_context}"

        # M8.2: Inject seasonal & cultural context into the prompt
        seasonal = SeasonalContext()
        seasonal_prompt = seasonal.get_prompt_injection(profile=profile)
        if seasonal_prompt:
            prompt = f"{prompt}\n\n{seasonal_prompt}"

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
            # Query user_profiles table directly using raw SQL
            # (UserProfile model class doesn't exist yet)
            result = self.db.execute(
                text("SELECT user_id, consent_ai, consent_analytics, household, pantry, schedule, preferences FROM user_profiles WHERE user_id = :user_id"),
                {"user_id": user_id}
            ).first()

            if not result:
                return self._default_profile()

            # Return profile data
            return {
                "user_id": result[0],
                "consent_ai": result[1],
                "consent_analytics": result[2],
                "household": result[3] or {},
                "pantry": result[4] or {},
                "schedule": result[5] or {},
                "preferences": result[6] or {},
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

    async def run_streaming(
        self,
        user_id: int,
        prompt: str,
        context: Dict[str, Any],
    ) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
        """
        Execute the streaming orchestration workflow.

        Yields tokens as they're generated, then the final result.

        Args:
            user_id: User ID
            prompt: User's natural language request
            context: Full context with profile, memories, domains

        Yields:
            Tuple of (token_text, final_result_or_none)
            - During streaming: (token, None)
            - At end: ("", {text, usage, cost_usd, meta})
        """
        # Step 1: Classify intent
        intent = classify_intent(prompt, context)

        # Step 2: Get user profile from context
        profile = context.get("profile", {})
        if not profile:
            profile = self._get_user_profile(user_id)

        # M8.1: Inject age-adaptive context into the prompt
        milestone_service = AgeMilestoneService()
        kids = (profile.get("household") or {}).get("kids") or []
        age_context = milestone_service.get_age_context_for_agent(kids, intent)
        if age_context:
            prompt = f"{prompt}\n\n{age_context}"

        # M8.2: Inject seasonal & cultural context into the prompt
        seasonal = SeasonalContext()
        seasonal_prompt = seasonal.get_prompt_injection(profile=profile)
        if seasonal_prompt:
            prompt = f"{prompt}\n\n{seasonal_prompt}"

        # Step 3: Route to appropriate agent's streaming method
        agent = self.agents.get(intent, self.agents["generic"])

        # Check if agent has streaming support
        if hasattr(agent, "run_streaming"):
            result = None
            async for token, final_result in agent.run_streaming(user_id, prompt, profile, context):
                if token:
                    yield (token, None)
                if final_result:
                    result = final_result

            # Add orchestration metadata
            if result:
                result["meta"]["intent"] = intent
                result["meta"]["agent"] = agent.name
                yield ("", result)
        else:
            # Fallback to non-streaming run
            result = await agent.run(user_id, prompt, profile, context)
            result["meta"]["intent"] = intent
            result["meta"]["agent"] = agent.name
            yield ("", result)

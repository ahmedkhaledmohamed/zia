"""
MealPlannerAgent - handles meal planning requests.

Uses a two-phase approach:
1. Planning: Generate a structured search query
2. RAG: Retrieve relevant recipes from knowledge base
3. Synthesis: Generate a natural language meal plan
"""
import os
import json
from datetime import date
from typing import Dict, Any

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.agents.routing import run_planner_routed, run_synthesis_routed
from gateway.store.artifacts import list_artifacts


class MealPlannerAgent(BaseAgent):
    """Agent for meal planning and recipe recommendations."""

    name = "meal_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute meal planning workflow.

        Steps:
        1. Extract household preferences from profile
        2. Generate search query using planning model
        3. Retrieve recipes from RAG
        4. Synthesize natural language meal plan

        Args:
            user_id: User ID
            prompt: Natural language meal planning request
            profile: User profile with household, pantry, preferences
            context: Additional context

        Returns:
            {
                "text": str (meal plan),
                "usage": {...},
                "cost_usd": float,
                "meta": {"recipes": [...], "query": str}
            }
        """
        # Extract preferences from profile
        household = profile.get("household", {})
        pantry = profile.get("pantry", {})
        preferences = profile.get("preferences", {})

        children = household.get("children", [])
        dietary_restrictions = []
        for child in children:
            dietary_restrictions.extend(child.get("dietary_restrictions", []))

        cuisines = preferences.get("cuisine", [])
        cooking_time = preferences.get("cooking_time", "30min")

        # Phase 1: Planning - generate search query
        planning_system = """You are a meal planning assistant.
Generate a concise search query to find recipes based on the user's request and household preferences.
Consider dietary restrictions, cuisines, and cooking time preferences.

Return ONLY a JSON object with this structure:
{
    "query": "brief search terms for recipe retrieval",
    "filters": {
        "dietary_restrictions": ["list", "of", "restrictions"],
        "max_time_minutes": 30
    }
}"""

        planning_user = f"""User request: {prompt}

Household info:
- Children: {len(children)} kids with dietary restrictions: {dietary_restrictions if dietary_restrictions else "none"}
- Preferred cuisines: {cuisines if cuisines else "any"}
- Cooking time: {cooking_time}
- Pantry staples: {pantry.get("staples", [])}

Generate a search query to find appropriate recipes."""

        planning_result = run_planner_routed(
            intent="meal_planning",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=300,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            search_query = plan.get("query", prompt)
            filters = plan.get("filters", {})
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            search_query = prompt
            filters = {"dietary_restrictions": dietary_restrictions}

        # Phase 2: RAG - retrieve recipes
        recipes = await embed_and_retrieve(
            query=search_query,
            k=6,
            domain="meal_planning",
        )

        # Phase 3: Synthesis - generate meal plan
        recipe_titles = [r.get("meta", {}).get("title", "Untitled") for r in recipes[:5]]

        # Fetch recent meal plans to ensure variety
        recent_artifacts = list_artifacts(user_id=user_id, artifact_type="meal_plan", limit=5)
        recent_titles = [art["title"] for art in recent_artifacts[:3]]  # Last 3 plans

        # Add current date context
        today = date.today().strftime("%B %d, %Y")  # e.g., "January 20, 2025"

        synthesis_system = """You are a helpful meal planning assistant.
Create a concise, family-friendly meal plan based on the retrieved recipes.
Include:
- Brief introduction
- 3-5 meal suggestions with descriptions
- Tips for preparation or customization

Keep it warm, practical, and encouraging.
IMPORTANT: Make sure this meal plan is fresh and different from the user's recent saved plans."""

        # Build variety instruction
        variety_note = ""
        if recent_titles:
            variety_note = f"\n\nThe user recently saved these meal plans:\n{', '.join(recent_titles)}\n\nMake this meal plan DIFFERENT and fresh - suggest new dishes, different cuisines, or varied cooking methods."

        synthesis_user = f"""Today's date: {today}

User request: {prompt}

Retrieved recipes:
{", ".join(recipe_titles)}

Dietary restrictions to consider: {dietary_restrictions if dietary_restrictions else "none"}{variety_note}

Create a helpful meal plan response."""

        synthesis_result = run_synthesis_routed(
            intent="meal_planning",
            user_prompt=synthesis_user,
            system=synthesis_system,
            user_id=user_id,
            max_tokens=800,
        )

        # Combine usage and cost
        total_usage = {
            "input_tokens": planning_result["usage"]["input_tokens"] + synthesis_result["usage"]["input_tokens"],
            "output_tokens": planning_result["usage"]["output_tokens"] + synthesis_result["usage"]["output_tokens"],
            "total_tokens": planning_result["usage"]["total_tokens"] + synthesis_result["usage"]["total_tokens"],
        }

        total_cost = planning_result["cost_usd"] + synthesis_result["cost_usd"]

        # Aggregate routing/cache metadata
        planning_meta = planning_result.get("meta", {})
        synthesis_meta = synthesis_result.get("meta", {})

        return {
            "text": synthesis_result["text"],
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "query": search_query,
                "filters": filters,
                "recipes": recipe_titles,
                "num_recipes_retrieved": len(recipes),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
            },
        }

"""
RoutineAgent - handles daily routine requests (bedtime, morning, etc.).

Uses a two-phase approach:
1. Planning: Determine routine type and age appropriateness
2. RAG: Retrieve relevant routine knowledge
3. Synthesis: Generate step-by-step routine guidance
"""
import os
import json
from datetime import date
from typing import Dict, Any

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.agents.routing import run_planner_routed, run_synthesis_routed
from gateway.store.artifacts import list_artifacts


class RoutineAgent(BaseAgent):
    """Agent for daily routine planning and guidance."""

    name = "routine_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute routine planning workflow.

        Steps:
        1. Extract child ages from profile
        2. Determine routine type and requirements
        3. Retrieve routine knowledge from RAG
        4. Synthesize step-by-step guidance

        Args:
            user_id: User ID
            prompt: Natural language routine request
            profile: User profile with household info
            context: Additional context

        Returns:
            {
                "text": str (routine guidance),
                "usage": {...},
                "cost_usd": float,
                "meta": {"routine_type": str, "age_range": str}
            }
        """
        # Extract household info from profile
        household = profile.get("household", {})
        schedule = profile.get("schedule", {})

        children = household.get("children", [])
        child_ages = [child.get("age") for child in children if child.get("age")]

        # Phase 1: Planning - determine routine type and requirements
        planning_system = """You are a routine planning assistant.
Analyze the user's request and determine what type of routine they need.

Return ONLY a JSON object with this structure:
{
    "routine_type": "bedtime|morning|nap|other",
    "age_range": "0-2|3-5|6-12",
    "search_query": "brief search terms for routine knowledge"
}"""

        planning_user = f"""User request: {prompt}

Children ages: {child_ages if child_ages else "not specified"}
Schedule info: {schedule}

Determine the routine type and search query."""

        planning_result = run_planner_routed(
            intent="routines",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            routine_type = plan.get("routine_type", "bedtime")
            age_range = plan.get("age_range", "3-5")
            search_query = plan.get("search_query", prompt)
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            routine_type = "bedtime"
            age_range = "3-5"
            search_query = prompt

        # Phase 2: RAG - retrieve routine knowledge
        knowledge = await embed_and_retrieve(
            query=search_query,
            k=4,
            domain="routines",
        )

        # Extract relevant context from retrieved knowledge
        knowledge_snippets = []
        for item in knowledge[:3]:
            content = item.get("content", "")
            # Take first 200 chars of each snippet
            knowledge_snippets.append(content[:200] + "...")

        # Fetch recent routines to ensure variety
        recent_artifacts = list_artifacts(user_id=user_id, artifact_type="bedtime_routine", limit=5)
        recent_titles = [art["title"] for art in recent_artifacts[:3]]  # Last 3 routines

        # Add current date context
        today = date.today().strftime("%B %d, %Y")  # e.g., "January 20, 2025"

        # Phase 3: Synthesis - generate routine guidance
        synthesis_system = """You are a caring parenting assistant.
Create a warm, practical daily routine guide based on the user's request and knowledge base.

Include:
- Brief introduction
- Step-by-step routine (5-8 steps)
- Tips for consistency and success
- Encouragement for the parent

Keep it age-appropriate, calm, and screen-free.
IMPORTANT: Make sure this routine is fresh and different from the user's recent saved routines."""

        # Build variety instruction
        variety_note = ""
        if recent_titles:
            variety_note = f"\n\nThe user recently saved these routines:\n{', '.join(recent_titles)}\n\nMake this routine DIFFERENT and fresh - suggest new activities, different sequences, or varied approaches."

        # Build knowledge string outside f-string to avoid backslash issue
        knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

        synthesis_user = f"""Today's date: {today}

User request: {prompt}

Routine type: {routine_type}
Child ages: {child_ages if child_ages else "general"}

Relevant knowledge:
{knowledge_str}{variety_note}

Create a helpful routine guide."""

        synthesis_result = run_synthesis_routed(
            intent="routines",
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
                "routine_type": routine_type,
                "age_range": age_range,
                "search_query": search_query,
                "num_knowledge_items": len(knowledge),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
            },
        }

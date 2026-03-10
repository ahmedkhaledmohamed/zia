"""
ChoresAgent - handles chore scheduling and household task planning.

Uses a two-phase approach:
1. Planning: Determine chore type, frequency, and timing
2. Synthesis: Generate practical chore schedule with family-friendly guidance
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction


class ChoresAgent(BaseAgent):
    """Agent for chore scheduling and household task management."""

    name = "chores_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute chore scheduling workflow.

        Steps:
        1. Extract household info from profile
        2. Determine chore type, frequency, and timing
        3. Generate practical chore schedule with tips

        Args:
            user_id: User ID
            prompt: Natural language chore request
            profile: User profile with household info
            context: Additional context

        Returns:
            {
                "text": str (chore guidance),
                "usage": {...},
                "cost_usd": float,
                "meta": {"chore_type": str, "frequency": str}
            }
        """
        # Extract household info from profile
        # Use `or {}` to handle explicit null values in profile
        household = profile.get("household") or {}
        schedule = profile.get("schedule") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        num_adults = household.get("adults") or 2

        # Step 44: Extract time context for time-aware chore planning
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Extract feedback instructions from context
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous chore plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning - determine chore details and weekly structure
        planning_system = """You are a household chore planning assistant.
Analyze the user's request and determine the chore details and weekly schedule.

Return ONLY a JSON object with this structure:
{
    "chore_type": "tidying|cleaning|organizing|cooking_prep|laundry|other",
    "frequency": "daily|weekdays|weekly|biweekly",
    "time_of_day": "morning|afternoon|evening",
    "duration_minutes": 15-60,
    "week": [
        {
            "label": "Monday",
            "tasks": ["Task 1", "Task 2"]
        }
    ]
}

The "week" array should contain 3-7 days with realistic, family-appropriate tasks."""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none"}
- Adults: {num_adults}
- Schedule: {schedule}

Determine the chore type, frequency, and timing."""

        planning_result = run_planner_routed(
            intent="chores",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=150,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON (e.g., null)")
            chore_type = plan.get("chore_type", "tidying")
            frequency = plan.get("frequency", "weekdays")
            time_of_day = plan.get("time_of_day", "evening")
            duration = plan.get("duration_minutes", 20)
            week_structure = plan.get("week", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            # Fallback if JSON parsing fails or returns non-dict
            chore_type = "tidying"
            frequency = "weekdays"
            time_of_day = "evening"
            duration = 20
            week_structure = []

        # Phase 2: Synthesis - generate chore schedule and guidance
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a practical parenting assistant helping with household management.
Create a warm, actionable chore routine guide.

Include:
- Brief introduction explaining the benefit
- Step-by-step routine (5-8 steps with specific times or order)
- Tips for getting kids involved (if applicable)
- Suggestions for consistency and making it fun
- Encouraging words for the parent

Keep it practical, specific, and family-friendly.{lang_instruction}"""

        # Step 44: Add time context to synthesis
        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        # M4.3: Build cross-domain context note
        cd_note = ""
        cross_domain = context.get("cross_domain", {})
        if cross_domain.get("cross_domain_prompt"):
            cd_note = f"\nCROSS-DOMAIN CONTEXT (routine and meal data that affects chore scheduling):\n{cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Chore details:
- Type: {chore_type}
- Frequency: {frequency}
- Time: {time_of_day}
- Duration: ~{duration} minutes
- Children ages: {child_ages if child_ages else "no children mentioned"}

Create a helpful chore routine guide that fits their family.{feedback_instructions}
{kg_note}{cd_note}"""

        synthesis_result = run_synthesis_routed(
            intent="chores",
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

        # Build structured artifact payload from week_structure
        generated_days_array = []
        for day_data in week_structure:
            day_label = day_data.get("label", "Unknown")
            task_strings = day_data.get("tasks", [])

            # Convert task strings into structured task objects
            tasks = []
            for task_str in task_strings:
                # For now, we don't auto-assign people - iOS can handle that
                task_obj = {
                    "title": task_str,
                    "assignee": None,
                    "duration_minutes": duration // max(len(task_strings), 1),  # Distribute duration
                    "kid_friendly": None,
                }
                tasks.append(task_obj)

            generated_days_array.append({
                "label": day_label,
                "tasks": tasks,
            })

        return {
            "text": synthesis_result["text"],
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "chore_type": chore_type,
                "frequency": frequency,
                "time_of_day": time_of_day,
                "duration_minutes": duration,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "chore_schedule",
                    "payload": {
                        "plan_text": synthesis_result["text"],
                        "days": generated_days_array,
                    },
                },
            },
        }

    async def run_streaming(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> "AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]":
        """
        Execute streaming chore scheduling workflow.

        Yields tokens as they're generated for real-time streaming to client.
        Planning phase is non-streaming, only synthesis streams.

        Yields:
            Tuple of (token_text, final_result_or_none)
            - During streaming: (token, None)
            - At end: ("", {text, usage, cost_usd, meta})
        """
        # Extract household info from profile (same as run())
        household = profile.get("household") or {}
        schedule = profile.get("schedule") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        num_adults = household.get("adults") or 2

        # Step 44: Extract time context for time-aware chore planning (streaming)
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Extract feedback instructions from context
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous chore plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a household chore planning assistant.
Analyze the user's request and determine the chore details and weekly schedule.

Return ONLY a JSON object with this structure:
{
    "chore_type": "tidying|cleaning|organizing|cooking_prep|laundry|other",
    "frequency": "daily|weekdays|weekly|biweekly",
    "time_of_day": "morning|afternoon|evening",
    "duration_minutes": 15-60,
    "week": [
        {
            "label": "Monday",
            "tasks": ["Task 1", "Task 2"]
        }
    ]
}

The "week" array should contain 3-7 days with realistic, family-appropriate tasks."""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none"}
- Adults: {num_adults}
- Schedule: {schedule}

Determine the chore type, frequency, and timing."""

        planning_result = run_planner_routed(
            intent="chores",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=150,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            chore_type = plan.get("chore_type", "tidying")
            frequency = plan.get("frequency", "weekdays")
            time_of_day = plan.get("time_of_day", "evening")
            duration = plan.get("duration_minutes", 20)
            week_structure = plan.get("week", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            chore_type = "tidying"
            frequency = "weekdays"
            time_of_day = "evening"
            duration = 20
            week_structure = []

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a practical parenting assistant helping with household management.
Create a warm, actionable chore routine guide.

Include:
- Brief introduction explaining the benefit
- Step-by-step routine (5-8 steps with specific times or order)
- Tips for getting kids involved (if applicable)
- Suggestions for consistency and making it fun
- Encouraging words for the parent

Keep it practical, specific, and family-friendly.{lang_instruction}"""

        # Step 44: Add time context to streaming synthesis
        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        # M4.3: Build cross-domain context note
        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (routine and meal data that affects chore scheduling):\n{_cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Chore details:
- Type: {chore_type}
- Frequency: {frequency}
- Time: {time_of_day}
- Duration: ~{duration} minutes
- Children ages: {child_ages if child_ages else "no children mentioned"}

Create a helpful chore routine guide that fits their family.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "chores", synthesis_user)

        # Streaming synthesis
        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=800, temperature=0.7):
            if token:
                full_text += token
                yield (token, None)
            if usage:
                usage_data = usage

        # Calculate totals
        planning_usage = planning_result["usage"]
        synth_usage = usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

        total_usage = {
            "input_tokens": planning_usage["input_tokens"] + synth_usage.get("input_tokens", 0),
            "output_tokens": planning_usage["output_tokens"] + synth_usage.get("output_tokens", 0),
            "total_tokens": planning_usage["total_tokens"] + synth_usage.get("total_tokens", 0),
        }

        total_cost = planning_result["cost_usd"] + (synth_usage.get("cost_usd", 0.0) if usage_data else 0.0)

        # Build artifact payload
        generated_days_array = []
        for day_data in week_structure:
            day_label = day_data.get("label", "Unknown")
            task_strings = day_data.get("tasks", [])

            tasks = []
            for task_str in task_strings:
                task_obj = {
                    "title": task_str,
                    "assignee": None,
                    "duration_minutes": duration // max(len(task_strings), 1),
                    "kid_friendly": None,
                }
                tasks.append(task_obj)

            generated_days_array.append({
                "label": day_label,
                "tasks": tasks,
            })

        planning_meta = planning_result.get("meta", {})

        yield ("", {
            "text": full_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "chore_type": chore_type,
                "frequency": frequency,
                "time_of_day": time_of_day,
                "duration_minutes": duration,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "chore_schedule",
                    "payload": {
                        "plan_text": full_text,
                        "days": generated_days_array,
                    },
                },
            },
        })

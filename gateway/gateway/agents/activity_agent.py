"""
ActivityAgent - handles activity and entertainment suggestions for families.

Uses a two-phase approach:
1. Planning: Determine activity type, setting, duration, and age range
2. Synthesis: Generate practical, age-appropriate activity ideas
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction


class ActivityAgent(BaseAgent):
    """Agent for generating age-appropriate activity and entertainment ideas."""

    name = "activity_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute activity suggestion workflow.

        Steps:
        1. Extract household info from profile
        2. Determine activity type, setting, and age range
        3. Generate specific activity ideas with materials and instructions
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        interests = preferences.get("interests", [])

        # Time context for season/weather awareness
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Feedback instructions
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous activity plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning
        planning_system = """You are a children's activity planning assistant.
Analyze the user's request and determine the activity details.

Return ONLY a JSON object with this structure:
{
    "activity_type": "creative|active|educational|sensory|cooking|outdoor|game",
    "setting": "indoor|outdoor|either",
    "duration_minutes": 30,
    "age_range": "3-7",
    "num_activities": 4,
    "theme": "optional theme based on user request"
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Interests: {interests if interests else "none specified"}

Determine the activity type, setting, duration, and age range."""

        planning_result = run_planner_routed(
            intent="activities",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            activity_type = plan.get("activity_type", "creative")
            setting = plan.get("setting", "either")
            duration = plan.get("duration_minutes", 30)
            age_range = plan.get("age_range", "3-10")
            num_activities = plan.get("num_activities", 4)
            theme = plan.get("theme", "")
        except (json.JSONDecodeError, ValueError, AttributeError):
            activity_type = "creative"
            setting = "either"
            duration = 30
            age_range = "3-10"
            num_activities = 4
            theme = ""

        # Phase 2: Synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a practical parenting assistant helping families find fun, engaging activities.
Generate specific, actionable activity ideas that parents can do with their kids right now.

Include for each activity:
- Clear title and brief description
- Step-by-step instructions
- Materials/supplies needed (use common household items when possible)
- Estimated time
- Age adaptations if children span different ages
- Parent involvement level (hands-on, supervise, or independent)

Keep suggestions practical, fun, and family-friendly. Prefer activities that use items already at home.{lang_instruction}"""

        # Time context
        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        # M4.1: Family knowledge
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        # M4.3: Cross-domain context
        cd_note = ""
        cross_domain = context.get("cross_domain", {})
        if cross_domain.get("cross_domain_prompt"):
            cd_note = f"\nCROSS-DOMAIN CONTEXT (routine and meal data that may affect activity timing):\n{cross_domain['cross_domain_prompt']}\n"

        theme_note = f"\nTheme requested: {theme}" if theme else ""

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Activity details:
- Type: {activity_type}
- Setting: {setting}
- Duration: ~{duration} minutes per activity
- Age range: {age_range}
- Number of activities: {num_activities}
- Children ages: {child_ages if child_ages else "not specified"}{theme_note}

Generate {num_activities} fun, specific activity ideas for this family.{feedback_instructions}
{kg_note}{cd_note}"""

        synthesis_result = run_synthesis_routed(
            intent="activities",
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

        planning_meta = planning_result.get("meta", {})
        synthesis_meta = synthesis_result.get("meta", {})

        return {
            "text": synthesis_result["text"],
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "activity_type": activity_type,
                "setting": setting,
                "duration_minutes": duration,
                "age_range": age_range,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "activity_plan",
                    "payload": {
                        "plan_text": synthesis_result["text"],
                        "activity_type": activity_type,
                        "setting": setting,
                        "age_range": age_range,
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
        Execute streaming activity suggestion workflow.

        Planning phase is non-streaming, only synthesis streams.
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        interests = preferences.get("interests", [])

        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous activity plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a children's activity planning assistant.
Analyze the user's request and determine the activity details.

Return ONLY a JSON object with this structure:
{
    "activity_type": "creative|active|educational|sensory|cooking|outdoor|game",
    "setting": "indoor|outdoor|either",
    "duration_minutes": 30,
    "age_range": "3-7",
    "num_activities": 4,
    "theme": "optional theme based on user request"
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Interests: {interests if interests else "none specified"}

Determine the activity type, setting, duration, and age range."""

        planning_result = run_planner_routed(
            intent="activities",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            activity_type = plan.get("activity_type", "creative")
            setting = plan.get("setting", "either")
            duration = plan.get("duration_minutes", 30)
            age_range = plan.get("age_range", "3-10")
            num_activities = plan.get("num_activities", 4)
            theme = plan.get("theme", "")
        except (json.JSONDecodeError, ValueError, AttributeError):
            activity_type = "creative"
            setting = "either"
            duration = 30
            age_range = "3-10"
            num_activities = 4
            theme = ""

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a practical parenting assistant helping families find fun, engaging activities.
Generate specific, actionable activity ideas that parents can do with their kids right now.

Include for each activity:
- Clear title and brief description
- Step-by-step instructions
- Materials/supplies needed (use common household items when possible)
- Estimated time
- Age adaptations if children span different ages
- Parent involvement level (hands-on, supervise, or independent)

Keep suggestions practical, fun, and family-friendly. Prefer activities that use items already at home.{lang_instruction}"""

        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (routine and meal data that may affect activity timing):\n{_cross_domain['cross_domain_prompt']}\n"

        theme_note = f"\nTheme requested: {theme}" if theme else ""

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Activity details:
- Type: {activity_type}
- Setting: {setting}
- Duration: ~{duration} minutes per activity
- Age range: {age_range}
- Number of activities: {num_activities}
- Children ages: {child_ages if child_ages else "not specified"}{theme_note}

Generate {num_activities} fun, specific activity ideas for this family.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "activities", synthesis_user)

        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=800, temperature=0.7):
            if token:
                full_text += token
                yield (token, None)
            if usage:
                usage_data = usage

        planning_usage = planning_result["usage"]
        synth_usage = usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

        total_usage = {
            "input_tokens": planning_usage["input_tokens"] + synth_usage.get("input_tokens", 0),
            "output_tokens": planning_usage["output_tokens"] + synth_usage.get("output_tokens", 0),
            "total_tokens": planning_usage["total_tokens"] + synth_usage.get("total_tokens", 0),
        }
        total_cost = planning_result["cost_usd"] + (synth_usage.get("cost_usd", 0.0) if usage_data else 0.0)

        planning_meta = planning_result.get("meta", {})

        yield ("", {
            "text": full_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "activity_type": activity_type,
                "setting": setting,
                "duration_minutes": duration,
                "age_range": age_range,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "activity_plan",
                    "payload": {
                        "plan_text": full_text,
                        "activity_type": activity_type,
                        "setting": setting,
                        "age_range": age_range,
                    },
                },
            },
        })

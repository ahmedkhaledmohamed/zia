"""
SchoolAgent - handles school logistics and lunch box planning for families.

Uses a two-phase approach:
1. Planning: Determine request type (lunch plan, supply list, teacher email, field trip prep)
2. Synthesis: Generate practical, allergy-safe school content
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction


class SchoolAgent(BaseAgent):
    """Agent for school logistics, lunch box planning, and teacher communication."""

    name = "school_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute school/lunch planning workflow.

        Steps:
        1. Extract household info and dietary restrictions from profile
        2. Determine request type and school context
        3. Generate lunch plans, supply lists, or teacher emails
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]

        # Extract allergies from all children (CRITICAL safety pattern from meal_agent)
        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nCRITICAL ALLERGY SAFETY:\nFamily has allergies to: {', '.join(set(allergies))}\nDO NOT suggest any lunch items containing these ingredients!\n"

        # Time context for season awareness
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Feedback instructions
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous school plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning
        planning_system = """You are a school and lunch planning assistant for parents.
Analyze the user's request and determine the school-related details.

Return ONLY a JSON object with this structure:
{
    "request_type": "lunch_plan|supply_list|teacher_email|field_trip_prep",
    "child_ages": [6, 9],
    "school_days": 5,
    "dietary_restrictions": ["nut-free"],
    "prep_time_budget_minutes": 15,
    "week_structure": [
        {"day": "Monday", "main": "", "side": "", "snack": ""}
    ]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Dietary restrictions/allergies: {list(set(allergies)) if allergies else "none specified"}
- Preferences: {preferences.get("cuisines", []) if preferences else "none specified"}

Determine the request type, school days, and prep time budget."""

        planning_result = run_planner_routed(
            intent="school",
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
            request_type = plan.get("request_type", "lunch_plan")
            school_days = plan.get("school_days", 5)
            prep_time = plan.get("prep_time_budget_minutes", 15)
            week_structure = plan.get("week_structure", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            request_type = "lunch_plan"
            school_days = 5
            prep_time = 15
            week_structure = []

        # Phase 2: Synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(request_type, lang_instruction)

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
            cd_note = f"\nCROSS-DOMAIN CONTEXT (meal and routine data that may affect school planning):\n{cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

School details:
- Request type: {request_type}
- Children ages: {child_ages if child_ages else "not specified"}
- School days: {school_days}
- Prep time budget: ~{prep_time} minutes per lunch
{allergy_note}
Generate a helpful, practical response for this family.{feedback_instructions}
{kg_note}{cd_note}"""

        synthesis_result = run_synthesis_routed(
            intent="school",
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
                "request_type": request_type,
                "school_days": school_days,
                "prep_time_minutes": prep_time,
                "has_allergies": bool(allergies),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "lunch_plan",
                    "payload": {
                        "plan_text": synthesis_result["text"],
                        "request_type": request_type,
                        "lunches": week_structure,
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
        Execute streaming school/lunch planning workflow.

        Planning phase is non-streaming, only synthesis streams.
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]

        # Extract allergies (CRITICAL safety pattern)
        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nCRITICAL ALLERGY SAFETY:\nFamily has allergies to: {', '.join(set(allergies))}\nDO NOT suggest any lunch items containing these ingredients!\n"

        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous school plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a school and lunch planning assistant for parents.
Analyze the user's request and determine the school-related details.

Return ONLY a JSON object with this structure:
{
    "request_type": "lunch_plan|supply_list|teacher_email|field_trip_prep",
    "child_ages": [6, 9],
    "school_days": 5,
    "dietary_restrictions": ["nut-free"],
    "prep_time_budget_minutes": 15,
    "week_structure": [
        {"day": "Monday", "main": "", "side": "", "snack": ""}
    ]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Dietary restrictions/allergies: {list(set(allergies)) if allergies else "none specified"}
- Preferences: {preferences.get("cuisines", []) if preferences else "none specified"}

Determine the request type, school days, and prep time budget."""

        planning_result = run_planner_routed(
            intent="school",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            request_type = plan.get("request_type", "lunch_plan")
            school_days = plan.get("school_days", 5)
            prep_time = plan.get("prep_time_budget_minutes", 15)
            week_structure = plan.get("week_structure", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            request_type = "lunch_plan"
            school_days = 5
            prep_time = 15
            week_structure = []

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(request_type, lang_instruction)

        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (meal and routine data that may affect school planning):\n{_cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

School details:
- Request type: {request_type}
- Children ages: {child_ages if child_ages else "not specified"}
- School days: {school_days}
- Prep time budget: ~{prep_time} minutes per lunch
{allergy_note}
Generate a helpful, practical response for this family.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "school", synthesis_user)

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
                "request_type": request_type,
                "school_days": school_days,
                "prep_time_minutes": prep_time,
                "has_allergies": bool(allergies),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "lunch_plan",
                    "payload": {
                        "plan_text": full_text,
                        "request_type": request_type,
                        "lunches": week_structure,
                    },
                },
            },
        })

    @staticmethod
    def _build_synthesis_system(request_type: str, lang_instruction: str) -> str:
        """Build the synthesis system prompt based on request type."""
        if request_type == "lunch_plan":
            return f"""You are a practical parenting assistant helping families plan school lunches.
Generate a weekly lunch box rotation plan that kids will actually eat.

Include for each day:
- Main item (sandwich, wrap, pasta, etc.)
- Side (fruit, veggies, crackers, etc.)
- Snack (yogurt, cheese, trail mix, etc.)
- Prep time estimate
- Make-ahead tips for busy mornings

Guidelines:
- No repeat mains across the week
- Use common, affordable ingredients
- Include variety in textures and food groups
- Note any items that can be prepped in advance on Sunday
- Keep portions age-appropriate
- Flag any common allergens present in each item

Keep suggestions practical, kid-friendly, and nutritious.{lang_instruction}"""

        elif request_type == "supply_list":
            return f"""You are a practical parenting assistant helping families prepare for school.
Generate a grade-appropriate school supply checklist.

Include:
- Essential supplies organized by category
- Budget-friendly alternatives where possible
- Quantities needed
- Tips for labeling and organizing
- Items that can be reused from previous years

Keep it practical and budget-conscious.{lang_instruction}"""

        elif request_type == "teacher_email":
            return f"""You are a practical parenting assistant helping families communicate with teachers.
Generate a professional, warm email template for the requested scenario.

Guidelines:
- Keep the tone friendly but respectful
- Be concise — teachers are busy
- Include specific details the parent should fill in
- Suggest follow-up actions if appropriate

Common scenarios: absence notification, concern about child, thank-you note, meeting request, field trip question.{lang_instruction}"""

        elif request_type == "field_trip_prep":
            return f"""You are a practical parenting assistant helping families prepare for school field trips.
Generate a comprehensive field trip preparation guide.

Include:
- Packing checklist (weather-appropriate)
- Snack and lunch ideas (easy to eat on the go)
- What to wear recommendations
- Items to label
- Permission slip reminders
- Tips for the parent chaperone (if applicable)

Keep it practical and age-appropriate.{lang_instruction}"""

        else:
            return f"""You are a practical parenting assistant helping with school-related planning.
Provide helpful, actionable advice for the parent's school-related question.

Keep suggestions practical, specific, and family-friendly.{lang_instruction}"""

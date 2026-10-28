"""
EventAgent - handles event planning and celebrations for families.

Uses a two-phase approach:
1. Planning: Determine event type, theme, guest count, and timeline
2. Synthesis: Generate multi-section event plan (timeline, activities, menu, supplies, budget)
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction


class EventAgent(BaseAgent):
    """Agent for planning birthday parties, holidays, playdates, and family events."""

    name = "event_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute event planning workflow.

        Steps:
        1. Extract household info and dietary restrictions
        2. Determine event type, theme, and logistics
        3. Generate multi-section event plan
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        child_names = [child.get("name", "child") for child in children]

        # Extract allergies for menu planning
        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nDIETARY RESTRICTIONS:\nFamily has allergies/restrictions: {', '.join(set(allergies))}\nEnsure all food suggestions are safe!\n"

        # Time context
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Feedback instructions
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous event plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning
        planning_system = """You are a family event planning assistant.
Analyze the user's request and determine the event details.

Return ONLY a JSON object with this structure:
{
    "event_type": "birthday_party|holiday|playdate|family_gathering|school_event|seasonal",
    "child_name": "Emma",
    "child_age": 5,
    "guest_count": 10,
    "budget_level": "low|medium|high",
    "theme": "dinosaurs",
    "duration_hours": 3,
    "venue": "home|park|venue",
    "dietary_restrictions": ["nut-free"],
    "timeline_sections": ["2_weeks_before", "1_week_before", "day_before", "day_of", "during", "after"]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children: {[{"name": c.get("name", "child"), "age": c.get("age")} for c in children] if children else "none specified"}
- Dietary restrictions: {list(set(allergies)) if allergies else "none specified"}

Determine the event type, theme, guest count, and logistics."""

        planning_result = run_planner_routed(
            intent="events",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=250,
        )

        # Parse planning output
        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            event_type = plan.get("event_type", "birthday_party")
            child_name = plan.get("child_name", child_names[0] if child_names else "your child")
            child_age = plan.get("child_age")
            guest_count = plan.get("guest_count", 10)
            budget_level = plan.get("budget_level", "medium")
            theme = plan.get("theme", "")
            duration_hours = plan.get("duration_hours", 3)
            venue = plan.get("venue", "home")
            timeline_sections = plan.get("timeline_sections", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            event_type = "birthday_party"
            child_name = child_names[0] if child_names else "your child"
            child_age = child_ages[0] if child_ages else None
            guest_count = 10
            budget_level = "medium"
            theme = ""
            duration_hours = 3
            venue = "home"
            timeline_sections = []

        # Phase 2: Synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(event_type, lang_instruction)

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
            cd_note = f"\nCROSS-DOMAIN CONTEXT (meal, activity, and routine data for holistic planning):\n{cross_domain['cross_domain_prompt']}\n"

        theme_note = f"\nTheme: {theme}" if theme else ""
        age_display = f"{child_age} years old" if child_age else "age not specified"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Event details:
- Type: {event_type}
- Child: {child_name} ({age_display})
- Guest count: ~{guest_count}
- Budget: {budget_level}
- Duration: ~{duration_hours} hours
- Venue: {venue}{theme_note}
{allergy_note}
Create a comprehensive event plan with timeline, activities, menu, supplies, and budget estimate.{feedback_instructions}
{kg_note}{cd_note}"""

        synthesis_result = run_synthesis_routed(
            intent="events",
            user_prompt=synthesis_user,
            system=synthesis_system,
            user_id=user_id,
            max_tokens=1200,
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
                "event_type": event_type,
                "theme": theme,
                "guest_count": guest_count,
                "budget_level": budget_level,
                "venue": venue,
                "duration_hours": duration_hours,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "event_plan",
                    "payload": {
                        "plan_text": synthesis_result["text"],
                        "event_type": event_type,
                        "theme": theme,
                        "guest_count": guest_count,
                        "timeline": timeline_sections,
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
        Execute streaming event planning workflow.

        Planning phase is non-streaming, only synthesis streams.
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        child_names = [child.get("name", "child") for child in children]

        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nDIETARY RESTRICTIONS:\nFamily has allergies/restrictions: {', '.join(set(allergies))}\nEnsure all food suggestions are safe!\n"

        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous event plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a family event planning assistant.
Analyze the user's request and determine the event details.

Return ONLY a JSON object with this structure:
{
    "event_type": "birthday_party|holiday|playdate|family_gathering|school_event|seasonal",
    "child_name": "Emma",
    "child_age": 5,
    "guest_count": 10,
    "budget_level": "low|medium|high",
    "theme": "dinosaurs",
    "duration_hours": 3,
    "venue": "home|park|venue",
    "dietary_restrictions": ["nut-free"],
    "timeline_sections": ["2_weeks_before", "1_week_before", "day_before", "day_of", "during", "after"]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children: {[{"name": c.get("name", "child"), "age": c.get("age")} for c in children] if children else "none specified"}
- Dietary restrictions: {list(set(allergies)) if allergies else "none specified"}

Determine the event type, theme, guest count, and logistics."""

        planning_result = run_planner_routed(
            intent="events",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=250,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            event_type = plan.get("event_type", "birthday_party")
            child_name = plan.get("child_name", child_names[0] if child_names else "your child")
            child_age = plan.get("child_age")
            guest_count = plan.get("guest_count", 10)
            budget_level = plan.get("budget_level", "medium")
            theme = plan.get("theme", "")
            duration_hours = plan.get("duration_hours", 3)
            venue = plan.get("venue", "home")
            timeline_sections = plan.get("timeline_sections", [])
        except (json.JSONDecodeError, ValueError, AttributeError):
            event_type = "birthday_party"
            child_name = child_names[0] if child_names else "your child"
            child_age = child_ages[0] if child_ages else None
            guest_count = 10
            budget_level = "medium"
            theme = ""
            duration_hours = 3
            venue = "home"
            timeline_sections = []

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(event_type, lang_instruction)

        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (meal, activity, and routine data for holistic planning):\n{_cross_domain['cross_domain_prompt']}\n"

        theme_note = f"\nTheme: {theme}" if theme else ""
        age_display = f"{child_age} years old" if child_age else "age not specified"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Event details:
- Type: {event_type}
- Child: {child_name} ({age_display})
- Guest count: ~{guest_count}
- Budget: {budget_level}
- Duration: ~{duration_hours} hours
- Venue: {venue}{theme_note}
{allergy_note}
Create a comprehensive event plan with timeline, activities, menu, supplies, and budget estimate.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "events", synthesis_user)

        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=1200, temperature=0.7):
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
                "event_type": event_type,
                "theme": theme,
                "guest_count": guest_count,
                "budget_level": budget_level,
                "venue": venue,
                "duration_hours": duration_hours,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "event_plan",
                    "payload": {
                        "plan_text": full_text,
                        "event_type": event_type,
                        "theme": theme,
                        "guest_count": guest_count,
                        "timeline": timeline_sections,
                    },
                },
            },
        })

    @staticmethod
    def _build_synthesis_system(event_type: str, lang_instruction: str) -> str:
        """Build the synthesis system prompt based on event type."""
        if event_type == "playdate":
            return f"""You are a warm, organized parenting assistant helping plan a playdate.

Generate a simple playdate plan including:

1. **Activities** (2-3 age-appropriate options)
   - An icebreaker/warm-up activity
   - A main activity
   - A calm-down activity

2. **Snacks**
   - 2-3 simple, kid-friendly snack ideas
   - Note any allergen considerations

3. **Timing**
   - Suggested duration and flow
   - When to serve snacks

4. **Parent Communication**
   - What to tell the other parent (allergies, pickup time, house rules)

Keep it simple and low-stress — playdates should be fun, not a production.{lang_instruction}"""

        elif event_type == "holiday":
            return f"""You are a warm, organized family event planning assistant helping with holiday celebrations.

Generate a comprehensive holiday plan including:

1. **Countdown/Preparation Timeline**
   - Week-by-week prep tasks leading up to the holiday
   - What can be done ahead of time

2. **Traditions & Activities**
   - Age-appropriate holiday activities and crafts
   - Family tradition suggestions
   - Cultural/religious elements (respectful and inclusive)

3. **Holiday Menu**
   - Kid-friendly dishes alongside traditional fare
   - Prep-ahead recipes
   - Respect dietary restrictions

4. **Decorations & Atmosphere**
   - Theme-appropriate decoration ideas
   - Kid-involved craft decorations

5. **Gift Ideas** (if applicable)
   - Age-appropriate, budget-conscious suggestions

Keep the tone warm and family-focused. Emphasize togetherness over perfection.{lang_instruction}"""

        else:
            # birthday_party, family_gathering, school_event, seasonal
            return f"""You are a warm, organized family event planning assistant.

Generate a comprehensive event plan with these sections:

1. **Planning Timeline**
   - 2 weeks before: invitations, theme decisions, venue confirmation
   - 1 week before: decorations, menu finalization, supply shopping
   - Day before: prep food, set up decorations, charge camera
   - Day of: final setup, event flow, cleanup plan

2. **Activities & Entertainment** (age-appropriate)
   - Arrival icebreaker activity
   - 2-3 main activities/games with timing
   - Calm-down activity before cake/departure
   - Backup plan for weather/energy changes

3. **Menu Suggestions**
   - Kid-friendly main food options
   - Simple prep-ahead ideas
   - Cake/dessert matching the theme
   - Drink options (kid and adult)
   - Respect all dietary restrictions

4. **Supplies Checklist**
   - Decorations (themed)
   - Party favors
   - Tableware and serving items
   - Activity materials
   - Cleanup supplies

5. **Budget Estimate**
   - Rough cost breakdown by category
   - Money-saving tips

Keep suggestions practical, fun, and stress-reducing for the parent. The goal is a memorable event without overwhelm.{lang_instruction}"""

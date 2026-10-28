"""
TravelAgent - handles travel planning and outings for families with kids.

Uses a two-phase approach:
1. Planning: Determine trip type, duration, and packing needs
2. Synthesis: Generate packing checklists, travel day schedules, and routine tips
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction


class TravelAgent(BaseAgent):
    """Agent for family travel planning, packing lists, and travel day schedules."""

    name = "travel_planner"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute travel planning workflow.

        Steps:
        1. Extract household info from profile
        2. Determine trip type, duration, and logistics
        3. Generate packing list, travel schedule, and routine tips
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]

        # Extract allergies and health considerations
        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nDIETARY/HEALTH NOTE:\nFamily has allergies/restrictions: {', '.join(set(allergies))}\nInclude relevant medications and safe snack options in packing list.\n"

        # Time context
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Feedback instructions
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous travel plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning
        planning_system = """You are a family travel planning assistant.
Analyze the user's request and determine the travel details.

Return ONLY a JSON object with this structure:
{
    "trip_type": "flight|road_trip|beach|camping|city|theme_park|visiting_family",
    "duration_days": 5,
    "child_ages": [2, 6],
    "destination_type": "domestic|international",
    "climate": "warm|cold|mixed",
    "accommodation": "hotel|airbnb|family|camping",
    "packing_categories": ["essentials", "clothing", "entertainment", "food", "safety", "gear"]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Dietary restrictions: {list(set(allergies)) if allergies else "none specified"}

Determine the trip type, duration, and packing needs."""

        planning_result = run_planner_routed(
            intent="travel",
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
            trip_type = plan.get("trip_type", "flight")
            duration_days = plan.get("duration_days", 5)
            destination_type = plan.get("destination_type", "domestic")
            climate = plan.get("climate", "mixed")
            accommodation = plan.get("accommodation", "hotel")
            packing_categories = plan.get("packing_categories", ["essentials", "clothing", "entertainment", "food", "safety"])
        except (json.JSONDecodeError, ValueError, AttributeError):
            trip_type = "flight"
            duration_days = 5
            destination_type = "domestic"
            climate = "mixed"
            accommodation = "hotel"
            packing_categories = ["essentials", "clothing", "entertainment", "food", "safety"]

        # Phase 2: Synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(trip_type, lang_instruction)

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
            cd_note = f"\nCROSS-DOMAIN CONTEXT (routine and meal data for maintaining schedules while traveling):\n{cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Travel details:
- Trip type: {trip_type}
- Duration: {duration_days} days
- Children ages: {child_ages if child_ages else "not specified"}
- Destination: {destination_type}
- Climate: {climate}
- Accommodation: {accommodation}
- Packing categories: {', '.join(packing_categories)}
{allergy_note}
Create a comprehensive travel plan with packing list, travel day schedule, and routine tips.{feedback_instructions}
{kg_note}{cd_note}"""

        synthesis_result = run_synthesis_routed(
            intent="travel",
            user_prompt=synthesis_user,
            system=synthesis_system,
            user_id=user_id,
            max_tokens=1000,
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
                "trip_type": trip_type,
                "duration_days": duration_days,
                "destination_type": destination_type,
                "climate": climate,
                "accommodation": accommodation,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "travel_plan",
                    "payload": {
                        "plan_text": synthesis_result["text"],
                        "trip_type": trip_type,
                        "duration_days": duration_days,
                        "packing_categories": packing_categories,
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
        Execute streaming travel planning workflow.

        Planning phase is non-streaming, only synthesis streams.
        """
        household = profile.get("household") or {}
        preferences = profile.get("preferences") or {}

        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]

        allergies = []
        for child in children:
            child_allergies = child.get("dietary_restrictions", [])
            allergies.extend(child_allergies)

        allergy_note = ""
        if allergies:
            allergy_note = f"\n\nDIETARY/HEALTH NOTE:\nFamily has allergies/restrictions: {', '.join(set(allergies))}\nInclude relevant medications and safe snack options in packing list.\n"

        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous travel plans. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a family travel planning assistant.
Analyze the user's request and determine the travel details.

Return ONLY a JSON object with this structure:
{
    "trip_type": "flight|road_trip|beach|camping|city|theme_park|visiting_family",
    "duration_days": 5,
    "child_ages": [2, 6],
    "destination_type": "domestic|international",
    "climate": "warm|cold|mixed",
    "accommodation": "hotel|airbnb|family|camping",
    "packing_categories": ["essentials", "clothing", "entertainment", "food", "safety", "gear"]
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children ages: {child_ages if child_ages else "none specified"}
- Dietary restrictions: {list(set(allergies)) if allergies else "none specified"}

Determine the trip type, duration, and packing needs."""

        planning_result = run_planner_routed(
            intent="travel",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            trip_type = plan.get("trip_type", "flight")
            duration_days = plan.get("duration_days", 5)
            destination_type = plan.get("destination_type", "domestic")
            climate = plan.get("climate", "mixed")
            accommodation = plan.get("accommodation", "hotel")
            packing_categories = plan.get("packing_categories", ["essentials", "clothing", "entertainment", "food", "safety"])
        except (json.JSONDecodeError, ValueError, AttributeError):
            trip_type = "flight"
            duration_days = 5
            destination_type = "domestic"
            climate = "mixed"
            accommodation = "hotel"
            packing_categories = ["essentials", "clothing", "entertainment", "food", "safety"]

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(trip_type, lang_instruction)

        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (routine and meal data for maintaining schedules while traveling):\n{_cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

Travel details:
- Trip type: {trip_type}
- Duration: {duration_days} days
- Children ages: {child_ages if child_ages else "not specified"}
- Destination: {destination_type}
- Climate: {climate}
- Accommodation: {accommodation}
- Packing categories: {', '.join(packing_categories)}
{allergy_note}
Create a comprehensive travel plan with packing list, travel day schedule, and routine tips.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "travel", synthesis_user)

        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=1000, temperature=0.7):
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
                "trip_type": trip_type,
                "duration_days": duration_days,
                "destination_type": destination_type,
                "climate": climate,
                "accommodation": accommodation,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "travel_plan",
                    "payload": {
                        "plan_text": full_text,
                        "trip_type": trip_type,
                        "duration_days": duration_days,
                        "packing_categories": packing_categories,
                    },
                },
            },
        })

    @staticmethod
    def _build_synthesis_system(trip_type: str, lang_instruction: str) -> str:
        """Build the synthesis system prompt based on trip type."""
        flight_tips = ""
        if trip_type == "flight":
            flight_tips = """
**Flight-Specific Tips:**
- TSA tips with kids (liquids, strollers, car seats through security)
- What to pack in carry-on vs checked luggage
- Ear pressure relief for young children (nursing, pacifier, snacks during takeoff/landing)
- Booking tips: bulkhead seats, aisle for quick access, timing flights around naps
- Gate-checking strollers
"""

        road_trip_tips = ""
        if trip_type == "road_trip":
            road_trip_tips = """
**Road Trip-Specific Tips:**
- Stop frequency: every 1.5-2 hours for toddlers, every 2-3 hours for older kids
- Car entertainment rotation: switch activities every 30-45 minutes
- Emergency car kit: extra clothes, plastic bags, paper towels, first aid
- Snack station setup in the car
- Audiobooks and podcast suggestions for family listening
"""

        camping_tips = ""
        if trip_type == "camping":
            camping_tips = """
**Camping-Specific Tips:**
- Extra layers and rain gear (weather changes quickly outdoors)
- Familiar comfort items for sleeping in tent
- Bug spray and sun protection (kid-safe formulas)
- Easy campfire-friendly meals
- Nature exploration activities by age
- Safety perimeter and buddy system
"""

        return f"""You are a practical, experienced family travel planning assistant.

Generate a comprehensive travel plan with these sections:

**1. Packing Checklist** (organized by category, age-adjusted):
- Essentials: documents, medications, diapers/wipes (if needed), first aid kit
- Clothing: weather-appropriate, layers, extra outfits (more for younger kids)
- Entertainment: age-appropriate activities for transit (coloring, tablet, books, fidgets)
- Food/Snacks: travel-friendly snacks, bottles/sippy cups, familiar comfort foods
- Safety: car seats, outlet covers for hotel, baby-proofing basics
- Gear: stroller, carrier, portable crib (age-dependent — skip for older kids)

Adjust ALL items based on child ages. A 2-year-old's list is very different from a 10-year-old's.

**2. Travel Day Schedule:**
- Departure prep timeline (what to do morning-of)
- Transit entertainment rotation (switch activities every 30-45 min for young kids)
- Meal and snack timing
- Nap considerations (for young children)
- Arrival and settling-in plan

**3. Routine Maintenance Tips:**
- Adapting bedtime routine for new environment
- Sleep environment tips (white noise app, familiar blanket/lovey)
- Meal routine adjustments
- Screen time guidelines (more flexible on travel days, that's OK)

**4. Destination Tips:**
- What to keep accessible (not in checked luggage or trunk)
- First day at destination plan
- Local emergency info to save in phone
{flight_tips}{road_trip_tips}{camping_tips}
Keep suggestions practical, age-specific, and stress-reducing. The goal is a smooth trip, not a perfect one.{lang_instruction}"""

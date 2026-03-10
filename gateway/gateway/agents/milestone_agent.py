"""
MilestoneAgent - handles developmental milestones and health guidance for families.

Uses a two-phase approach:
1. Planning: Determine request type (milestone check, sick day, growth concern)
2. Synthesis: Generate age-specific guidance with medical disclaimers

SAFETY-CRITICAL: Health-related synthesis always routes to Claude.
"""
import os
import json
from typing import Dict, Any, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_planner_routed
from gateway.agents.llm_runtime import run_synthesis, stream_llm_chat
from gateway.services.time_context import build_time_hints_for_chores
from gateway.services.localization import get_language_instruction

# Safety-critical model for health queries
HEALTH_MODEL = "anthropic/claude-3-5-sonnet-latest"

MEDICAL_DISCLAIMER = (
    "\n\n---\n*This is general guidance, not medical advice. "
    "Always consult your pediatrician for health concerns.*"
)


class MilestoneAgent(BaseAgent):
    """Agent for developmental milestones and health guidance.

    Safety-critical: sick-day and growth concern queries always use Claude.
    """

    name = "milestone_tracker"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute milestone/health guidance workflow.

        Steps:
        1. Extract child info from profile
        2. Determine request type and urgency
        3. Generate age-specific guidance with safety disclaimers
        """
        household = profile.get("household") or {}
        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        child_names = [child.get("name", "your child") for child in children]

        # Time context
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Feedback instructions
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous health guidance. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning
        planning_system = """You are a child development and health guidance assistant.
Analyze the user's request and determine the health/milestone details.

Return ONLY a JSON object with this structure:
{
    "request_type": "milestone_check|sick_day|growth_concern|general_health",
    "child_name": "Emma",
    "age_months": 18,
    "domain": "motor|language|social|cognitive|all",
    "symptoms": ["fever", "rash"],
    "urgency": "low|medium|high"
}

Urgency guidelines:
- high: difficulty breathing, unresponsiveness, seizure, severe bleeding, high fever in infant <3mo
- medium: persistent fever, vomiting, rash with fever, behavioral changes
- low: general milestone questions, minor symptoms, developmental curiosity"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children: {[{"name": c.get("name", "child"), "age": c.get("age")} for c in children] if children else "none specified"}

Determine the request type, child details, and urgency."""

        planning_result = run_planner_routed(
            intent="health",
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
            request_type = plan.get("request_type", "milestone_check")
            child_name = plan.get("child_name", child_names[0] if child_names else "your child")
            age_months = plan.get("age_months")
            domain = plan.get("domain", "all")
            symptoms = plan.get("symptoms", [])
            urgency = plan.get("urgency", "low")
        except (json.JSONDecodeError, ValueError, AttributeError):
            request_type = "milestone_check"
            child_name = child_names[0] if child_names else "your child"
            age_months = None
            domain = "all"
            symptoms = []
            urgency = "low"

        # Phase 2: Synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(request_type, urgency, lang_instruction)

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
            cd_note = f"\nCROSS-DOMAIN CONTEXT (routine and activity data that may relate to development):\n{cross_domain['cross_domain_prompt']}\n"

        age_display = f"{age_months} months" if age_months else "age not specified"
        symptoms_display = ", ".join(symptoms) if symptoms else "none reported"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

Child details:
- Name: {child_name}
- Age: {age_display}
- Request type: {request_type}
- Domain focus: {domain}
- Symptoms: {symptoms_display}
- Urgency: {urgency}

Provide helpful, age-specific guidance for this family.{feedback_instructions}
{kg_note}{cd_note}"""

        # Safety-critical: health queries use Claude directly
        if request_type in ("sick_day", "growth_concern"):
            model = HEALTH_MODEL
            synthesis_result = run_synthesis(
                model=model,
                system=synthesis_system,
                user=synthesis_user,
                max_tokens=1000,
            )
            synthesis_result.setdefault("meta", {})
            synthesis_result["meta"]["routed_model"] = model
            synthesis_result["meta"]["safety_routed"] = True
        else:
            from gateway.agents.routing import run_synthesis_routed
            synthesis_result = run_synthesis_routed(
                intent="health",
                user_prompt=synthesis_user,
                system=synthesis_system,
                user_id=user_id,
                max_tokens=1000,
            )
            synthesis_result["meta"]["safety_routed"] = False

        # Append medical disclaimer
        response_text = synthesis_result["text"] + MEDICAL_DISCLAIMER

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
            "text": response_text,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "request_type": request_type,
                "child_name": child_name,
                "age_months": age_months,
                "domain": domain,
                "urgency": urgency,
                "safety_routed": synthesis_meta.get("safety_routed", False),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
                "artifact": {
                    "type": "milestone_check",
                    "payload": {
                        "plan_text": response_text,
                        "child_name": child_name,
                        "age_months": age_months,
                        "domain": domain,
                        "request_type": request_type,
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
        Execute streaming milestone/health guidance workflow.

        Planning phase is non-streaming, only synthesis streams.
        Sick-day queries stream via Claude for safety.
        """
        household = profile.get("household") or {}
        children = household.get("children") or []
        child_ages = [child.get("age") for child in children if child.get("age")]
        child_names = [child.get("name", "your child") for child in children]

        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_chores(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous health guidance. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a child development and health guidance assistant.
Analyze the user's request and determine the health/milestone details.

Return ONLY a JSON object with this structure:
{
    "request_type": "milestone_check|sick_day|growth_concern|general_health",
    "child_name": "Emma",
    "age_months": 18,
    "domain": "motor|language|social|cognitive|all",
    "symptoms": ["fever", "rash"],
    "urgency": "low|medium|high"
}

Urgency guidelines:
- high: difficulty breathing, unresponsiveness, seizure, severe bleeding, high fever in infant <3mo
- medium: persistent fever, vomiting, rash with fever, behavioral changes
- low: general milestone questions, minor symptoms, developmental curiosity"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Household info:
- Children: {[{"name": c.get("name", "child"), "age": c.get("age")} for c in children] if children else "none specified"}

Determine the request type, child details, and urgency."""

        planning_result = run_planner_routed(
            intent="health",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            request_type = plan.get("request_type", "milestone_check")
            child_name = plan.get("child_name", child_names[0] if child_names else "your child")
            age_months = plan.get("age_months")
            domain = plan.get("domain", "all")
            symptoms = plan.get("symptoms", [])
            urgency = plan.get("urgency", "low")
        except (json.JSONDecodeError, ValueError, AttributeError):
            request_type = "milestone_check"
            child_name = child_names[0] if child_names else "your child"
            age_months = None
            domain = "all"
            symptoms = []
            urgency = "low"

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = self._build_synthesis_system(request_type, urgency, lang_instruction)

        day_type = time_ctx.get("day_type", {})
        time_of_day_ctx = time_ctx.get("time_of_day", {})

        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        _cd = ""
        _cross_domain = context.get("cross_domain", {})
        if _cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (routine and activity data that may relate to development):\n{_cross_domain['cross_domain_prompt']}\n"

        age_display = f"{age_months} months" if age_months else "age not specified"
        symptoms_display = ", ".join(symptoms) if symptoms else "none reported"

        synthesis_user = f"""User request: {prompt}

Current time: {time_of_day_ctx.get('label', '')} ({time_of_day_ctx.get('description', '')})
Day type: {day_type.get('day_label', '')}

Child details:
- Name: {child_name}
- Age: {age_display}
- Request type: {request_type}
- Domain focus: {domain}
- Symptoms: {symptoms_display}
- Urgency: {urgency}

Provide helpful, age-specific guidance for this family.{feedback_instructions}
{kg_note}{_cd}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        # Safety-critical: sick-day/growth queries stream via Claude
        if request_type in ("sick_day", "growth_concern"):
            model = HEALTH_MODEL
            safety_routed = True
        else:
            from gateway.agents.routing import choose_model
            model = choose_model("synthesis", "health", synthesis_user)
            safety_routed = False

        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=1000, temperature=0.7):
            if token:
                full_text += token
                yield (token, None)
            if usage:
                usage_data = usage

        # Stream the medical disclaimer
        yield (MEDICAL_DISCLAIMER, None)
        full_text += MEDICAL_DISCLAIMER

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
                "child_name": child_name,
                "age_months": age_months,
                "domain": domain,
                "urgency": urgency,
                "safety_routed": safety_routed,
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "artifact": {
                    "type": "milestone_check",
                    "payload": {
                        "plan_text": full_text,
                        "child_name": child_name,
                        "age_months": age_months,
                        "domain": domain,
                        "request_type": request_type,
                    },
                },
            },
        })

    @staticmethod
    def _build_synthesis_system(request_type: str, urgency: str, lang_instruction: str) -> str:
        """Build the synthesis system prompt based on request type and urgency."""
        emergency_prefix = ""
        if urgency == "high":
            emergency_prefix = """EMERGENCY: If the child is experiencing difficulty breathing, unresponsiveness, seizures, or severe bleeding, START your response with:

"CALL 911 (or your local emergency number) IMMEDIATELY."

Then provide guidance while waiting for emergency services.

"""

        if request_type == "milestone_check":
            return f"""{emergency_prefix}You are a warm, knowledgeable child development assistant helping parents understand their child's growth.

Provide an age-specific developmental milestone overview organized by domain:

1. **Motor Skills** (gross and fine motor)
   - What most children can do at this age
   - Activities to encourage development

2. **Language & Communication**
   - Expected vocabulary and communication skills
   - Ways to encourage language development

3. **Social & Emotional**
   - Social behaviors typical for this age
   - How to support emotional growth

4. **Cognitive**
   - Problem-solving and learning milestones
   - Educational play suggestions

For each domain, include:
- "On track" indicators (what's typical)
- Encouraging next-step activities
- When to mention to your pediatrician (red flags — frame gently, not alarmingly)

Tone: Warm, encouraging, non-anxious. Reassure parents that children develop at different paces.{lang_instruction}"""

        elif request_type == "sick_day":
            return f"""{emergency_prefix}You are a careful, compassionate health guidance assistant for parents.

IMPORTANT SAFETY RULES:
- NEVER diagnose conditions — only describe what symptoms might indicate
- ALWAYS recommend consulting a pediatrician for persistent or concerning symptoms
- For ANY high-urgency symptoms, recommend emergency services FIRST
- Use phrases like "this could indicate" not "your child has"

Provide structured sick-day guidance:

1. **Symptom Assessment**
   - What the symptoms might indicate (general categories, not diagnoses)
   - Severity indicators to watch for

2. **Home Care**
   - Age-appropriate comfort measures
   - Hydration and nutrition guidance
   - Rest recommendations

3. **When to Call Your Pediatrician**
   - Specific worsening signs to watch for
   - Time-based triggers (e.g., "if fever persists beyond 3 days")

4. **When to Seek Emergency Care**
   - Clear red-flag symptoms requiring immediate attention

Tone: Calm, reassuring, but clear about when to seek professional help.{lang_instruction}"""

        elif request_type == "growth_concern":
            return f"""{emergency_prefix}You are a supportive child development assistant helping parents with growth concerns.

IMPORTANT SAFETY RULES:
- NEVER diagnose developmental delays — only describe typical ranges
- ALWAYS recommend discussing concerns with a pediatrician
- Frame everything as "ranges" not "requirements"

Provide guidance on:
1. Typical developmental range for the child's age
2. Factors that can affect development pace (environment, temperament, etc.)
3. Activities that support the area of concern
4. When and how to bring it up with the pediatrician
5. Early intervention resources (general awareness)

Tone: Supportive, non-judgmental, encouraging. Validate the parent's concern while providing perspective.{lang_instruction}"""

        else:
            return f"""{emergency_prefix}You are a helpful parenting health and development assistant.

Provide practical, age-appropriate health and development guidance.
Always recommend consulting a pediatrician for specific health concerns.

Tone: Warm, practical, and reassuring.{lang_instruction}"""

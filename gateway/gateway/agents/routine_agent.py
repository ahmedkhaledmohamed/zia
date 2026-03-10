"""
RoutineAgent - handles daily routine requests (bedtime, morning, etc.).

Uses a two-phase approach:
1. Planning: Determine routine type and age appropriateness
2. RAG: Retrieve relevant routine knowledge
3. Synthesis: Generate step-by-step routine guidance with variety checking

Enhanced with structured step extraction for Run Mode (Step 42).
"""
import os
import json
import re
import numpy as np
from datetime import date
from typing import Dict, Any, List, AsyncGenerator, Tuple, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.agents.routing import run_planner_routed, run_synthesis_routed, choose_model
from gateway.agents.llm_runtime import stream_llm_chat
from gateway.store.artifacts import list_artifacts
from gateway.model_router import ModelRouter
from gateway.services.time_context import build_time_hints_for_routines
from gateway.services.localization import get_language_instruction


# Step icon mappings for Run Mode
STEP_ICON_MAPPINGS = {
    # Bath/hygiene activities
    "bath": "drop.fill",
    "shower": "drop.fill",
    "brush": "mouth.fill",
    "teeth": "mouth.fill",
    "wash": "hands.sparkles.fill",
    "potty": "toilet.fill",
    "toilet": "toilet.fill",
    "diaper": "figure.child",

    # Clothing/changing
    "pajamas": "tshirt.fill",
    "pj": "tshirt.fill",
    "change": "tshirt.fill",
    "dress": "tshirt.fill",
    "clothes": "tshirt.fill",

    # Reading/stories
    "book": "book.fill",
    "story": "book.fill",
    "read": "book.fill",

    # Sleep-related
    "bed": "bed.double.fill",
    "sleep": "moon.fill",
    "tuck": "bed.double.fill",
    "cuddle": "figure.2.and.child.holdinghands",
    "hug": "figure.2.and.child.holdinghands",
    "kiss": "heart.fill",

    # Music/sounds
    "song": "music.note",
    "lullaby": "music.note",
    "music": "music.note",
    "sing": "music.note",

    # Relaxation
    "breath": "wind",
    "relax": "sparkles",
    "calm": "sparkles",
    "meditation": "brain.head.profile",
    "stretch": "figure.flexibility",

    # Drinks/snacks
    "milk": "cup.and.saucer.fill",
    "drink": "cup.and.saucer.fill",
    "snack": "fork.knife",
    "water": "drop.fill",

    # Talking/prayers
    "talk": "bubble.left.and.bubble.right.fill",
    "chat": "bubble.left.and.bubble.right.fill",
    "pray": "hands.sparkles.fill",
    "prayer": "hands.sparkles.fill",

    # Cleanup
    "tidy": "sparkles",
    "clean": "sparkles",
    "toy": "teddybear.fill",

    # Lights
    "light": "lightbulb.fill",
    "lamp": "lamp.desk.fill",
    "dim": "moon.stars.fill",

    # Timer/countdown
    "timer": "timer",
    "countdown": "timer",
    "minute": "clock.fill",
}


def _get_step_icon(step_title: str) -> str:
    """
    Map a step title to an appropriate SF Symbol icon.

    Args:
        step_title: The title/name of the step

    Returns:
        SF Symbol name for the step
    """
    title_lower = step_title.lower()

    for keyword, icon in STEP_ICON_MAPPINGS.items():
        if keyword in title_lower:
            return icon

    # Default icon for unmatched steps
    return "circle.fill"


def _estimate_step_duration(step_title: str, step_description: str = "") -> int:
    """
    Estimate duration in minutes for a step based on its content.

    Args:
        step_title: The title of the step
        step_description: Optional description text

    Returns:
        Estimated duration in minutes
    """
    combined = f"{step_title} {step_description}".lower()

    # Extract explicit duration mentions
    time_patterns = [
        (r"(\d+)\s*(?:min|minute)", 1),  # "5 min" or "5 minutes"
        (r"(\d+)-(\d+)\s*(?:min|minute)", 2),  # "5-10 minutes" - use midpoint
    ]

    for pattern, group_type in time_patterns:
        match = re.search(pattern, combined)
        if match:
            if group_type == 1:
                return int(match.group(1))
            else:
                return (int(match.group(1)) + int(match.group(2))) // 2

    # Default durations by activity type
    if any(word in combined for word in ["bath", "shower"]):
        return 10
    if any(word in combined for word in ["book", "story", "read"]):
        return 10
    if any(word in combined for word in ["brush", "teeth"]):
        return 3
    if any(word in combined for word in ["pajama", "change", "dress"]):
        return 5
    if any(word in combined for word in ["song", "lullaby"]):
        return 5
    if any(word in combined for word in ["cuddle", "tuck", "hug"]):
        return 5
    if any(word in combined for word in ["pray", "prayer", "talk"]):
        return 5
    if any(word in combined for word in ["relax", "breath", "calm"]):
        return 5

    # Default
    return 5


def _extract_steps_from_text(text: str) -> List[Dict[str, Any]]:
    """
    Extract structured steps from routine plan text.

    Parses numbered or bulleted steps from the text and returns
    structured step data for Run Mode.

    Args:
        text: The full routine plan text

    Returns:
        List of step dictionaries with:
        - order: int (0-indexed)
        - title: str
        - description: str
        - icon: str (SF Symbol name)
        - duration_minutes: int
    """
    steps = []

    # Patterns to match step formats
    patterns = [
        # "1. Step title: description" or "1. Step title - description"
        r'^\s*(\d+)[.)\]]\s*[*•-]?\s*\**([^:.\n-]+?)\**\s*[:–-]\s*(.+?)$',
        # "1. Step title" (no description)
        r'^\s*(\d+)[.)\]]\s*[*•-]?\s*\**(.+?)\**\s*$',
        # "• Step title: description" or "- Step title: description"
        r'^\s*[•*-]\s*\**([^:.\n-]+?)\**\s*[:–-]\s*(.+?)$',
        # "Step 1: Title" format
        r'^\s*[Ss]tep\s*(\d+)\s*[:–-]\s*\**(.+?)\**\s*$',
    ]

    lines = text.split('\n')
    step_order = 0

    for line in lines:
        line = line.strip()
        if not line:
            continue

        matched = False

        # Try numbered patterns with descriptions
        match = re.match(patterns[0], line, re.IGNORECASE)
        if match:
            title = match.group(2).strip()
            description = match.group(3).strip()
            steps.append({
                "order": step_order,
                "title": title,
                "description": description,
                "icon": _get_step_icon(title),
                "duration_minutes": _estimate_step_duration(title, description),
            })
            step_order += 1
            matched = True
            continue

        # Try numbered patterns without descriptions
        match = re.match(patterns[1], line, re.IGNORECASE)
        if match:
            title = match.group(2).strip()
            # Skip if it looks like a header or intro text
            if len(title) > 100 or title.lower().startswith(("here", "this", "the", "a ")):
                continue
            steps.append({
                "order": step_order,
                "title": title,
                "description": "",
                "icon": _get_step_icon(title),
                "duration_minutes": _estimate_step_duration(title, ""),
            })
            step_order += 1
            matched = True
            continue

        # Try bullet patterns
        match = re.match(patterns[2], line, re.IGNORECASE)
        if match:
            title = match.group(1).strip()
            description = match.group(2).strip()
            # Skip if in tips/notes section
            if any(word in title.lower() for word in ["tip", "note", "remember", "important"]):
                continue
            steps.append({
                "order": step_order,
                "title": title,
                "description": description,
                "icon": _get_step_icon(title),
                "duration_minutes": _estimate_step_duration(title, description),
            })
            step_order += 1
            continue

        # Try "Step N:" format
        match = re.match(patterns[3], line, re.IGNORECASE)
        if match:
            title = match.group(2).strip()
            steps.append({
                "order": step_order,
                "title": title,
                "description": "",
                "icon": _get_step_icon(title),
                "duration_minutes": _estimate_step_duration(title, ""),
            })
            step_order += 1
            continue

    return steps


def _estimate_total_duration(steps: List[Dict[str, Any]]) -> int:
    """
    Calculate total estimated duration for all steps.

    Args:
        steps: List of step dictionaries with duration_minutes

    Returns:
        Total duration in minutes
    """
    return sum(step.get("duration_minutes", 5) for step in steps)


class RoutineAgent(BaseAgent):
    """Agent for daily routine planning and guidance."""

    name = "routine_planner"

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

    async def _check_similarity_with_recent(
        self,
        new_text: str,
        recent_texts: List[str],
        router: ModelRouter,
    ) -> float:
        """
        Check semantic similarity between new text and recent artifacts.

        Returns:
            Maximum similarity score (0-1) with any recent text.
        """
        if not recent_texts:
            return 0.0

        all_texts = [new_text] + recent_texts
        embeddings = await router.embed(all_texts)

        new_embedding = embeddings[0]
        recent_embeddings = embeddings[1:]

        similarities = [
            self._cosine_similarity(new_embedding, rec_emb)
            for rec_emb in recent_embeddings
        ]

        return max(similarities) if similarities else 0.0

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
        # Step 31: Extract household info from canonical profile structure
        # Use `or {}` to handle explicit null values in profile
        household = profile.get("household") or {}
        schedule = profile.get("schedule") or {}

        # Extract kids' ages from canonical structure
        kids = household.get("kids") or []
        child_ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]

        # Extract bedtime preferences from canonical structure
        bedtime_prefs = schedule.get("bedtime") or {}
        weekday_bedtime = bedtime_prefs.get("weekday") or ""
        weekend_bedtime = bedtime_prefs.get("weekend") or ""
        wind_down_minutes = bedtime_prefs.get("wind_down_minutes") or 0

        # Legacy: also check old children structure
        children = household.get("children") or []
        if not child_ages and children:
            child_ages = [child.get("age") for child in children if child.get("age")]

        # Step 31: Extract routine preferences from memories
        memories = context.get("memories", [])
        soothing_activities = []
        avoid_activities = []
        for mem in memories:
            val = mem.get("value", {})
            if isinstance(val, dict) and val.get("domain") == "routines":
                sentiment = val.get("sentiment", "")
                activity = val.get("activity", "")
                if sentiment == "like" and activity:
                    soothing_activities.append(activity)
                elif sentiment == "dislike" and activity:
                    avoid_activities.append(activity)
                # Also check for explicit avoid flag
                if val.get("avoid", False) and activity:
                    avoid_activities.append(activity)

        # Step 44: Extract time context for time-aware routine planning
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_routines(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Extract feedback instructions from context
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous routines. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning - determine routine type and requirements
        planning_system = """You are a routine planning assistant.
Analyze the user's request and determine what type of routine they need.

Return ONLY a JSON object with this structure:
{
    "routine_type": "bedtime|morning|nap|other",
    "age_range": "0-2|3-5|6-12",
    "search_query": "brief search terms for routine knowledge"
}"""

        # Step 31 + Step 44: Build planning prompt with personalization and time context
        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Children ages: {child_ages if child_ages else "not specified"}
Bedtime schedule:
- Weekday bedtime: {weekday_bedtime if weekday_bedtime else "not specified"}
- Weekend bedtime: {weekend_bedtime if weekend_bedtime else "not specified"}
- Wind-down time: {wind_down_minutes} minutes

Routine preferences from history:
- Soothing activities that helped: {soothing_activities[:5] if soothing_activities else "none recorded"}
- Activities to avoid: {avoid_activities[:5] if avoid_activities else "none recorded"}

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
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON (e.g., null)")
            routine_type = plan.get("routine_type", "bedtime")
            age_range = plan.get("age_range", "3-5")
            search_query = plan.get("search_query", prompt)
        except (json.JSONDecodeError, ValueError, AttributeError):
            # Fallback if JSON parsing fails or returns non-dict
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
        recent_titles = [art["title"] for art in recent_artifacts[:3]]
        recent_texts = [art["payload"].get("plan_text", "") for art in recent_artifacts[:3]]

        # Add current date context
        today = date.today().strftime("%B %d, %Y")

        # Similarity threshold
        SIMILARITY_THRESHOLD = float(os.getenv("ROUTINE_SIMILARITY_THRESHOLD", "0.75"))
        MAX_RETRIES = 2

        synthesis_result = None
        similarity_score = 1.0

        for attempt in range(MAX_RETRIES + 1):
            # Adjust variety emphasis based on attempt
            if attempt == 0:
                variety_emphasis = "Make sure this routine is fresh and different from the user's recent saved routines."
            elif attempt == 1:
                variety_emphasis = "CRITICAL: The previous routine was too similar. Generate a COMPLETELY DIFFERENT routine with different activities, sequences, and approaches."
            else:
                variety_emphasis = "URGENT: Generate a RADICALLY DIFFERENT routine. Try completely different activity types, timing structures, and engagement strategies."

            # Phase 3: Synthesis - generate routine guidance
            lang_instruction = get_language_instruction(context)
            synthesis_system = f"""You are a caring parenting assistant.
Create a warm, practical daily routine guide based on the user's request and knowledge base.

Include:
- Brief introduction
- Step-by-step routine (5-8 steps)
- Tips for consistency and success
- Encouragement for the parent

Keep it age-appropriate, calm, and screen-free.
IMPORTANT: {variety_emphasis}{lang_instruction}"""

            # Build variety instruction with increasing strength
            variety_note = ""
            if recent_titles:
                if attempt == 0:
                    variety_note = f"\n\nThe user recently saved these routines:\n{', '.join(recent_titles)}\n\nMake this routine DIFFERENT and fresh - suggest new activities, different sequences, or varied approaches."
                else:
                    variety_note = f"\n\n⚠️ VARIETY REQUIREMENT (Attempt {attempt + 1}):\nRecent routines: {', '.join(recent_titles)}\n\nYou MUST generate something completely different. Change the activity types, sequencing, and engagement approaches. Avoid any overlap with recent routines."

            # Build knowledge string outside f-string to avoid backslash issue
            knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

            # Step 31 + Step 44: Build synthesis prompt with full personalization and time context
            time_of_day = time_ctx.get("time_of_day", {})
            day_type = time_ctx.get("day_type", {})
            user_schedule = time_ctx.get("user_schedule", {})
            bedtime_countdown = user_schedule.get("bedtime", {})

            # M4.1: Build family knowledge note
            kg_note = ""
            if context.get("family_knowledge"):
                kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

            # M4.3: Build cross-domain context note
            cd_note = ""
            cd = context.get("cross_domain", {})
            if cd.get("cross_domain_prompt"):
                cd_note = f"\nCROSS-DOMAIN CONTEXT (meal timing and chore data that affects routines):\n{cd['cross_domain_prompt']}\n"

            synthesis_user = f"""Today's date: {today}
Current time: {time_of_day.get('label', '')} ({time_of_day.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

User request: {prompt}

Routine type: {routine_type}
Child ages: {child_ages if child_ages else "general"}

Schedule context:
- Weekday bedtime: {weekday_bedtime if weekday_bedtime else "not specified"}
- Weekend bedtime: {weekend_bedtime if weekend_bedtime else "not specified"}
- Wind-down time: {wind_down_minutes} minutes before bedtime
- Minutes until bedtime: {bedtime_countdown.get('minutes_until_bedtime', 'unknown')}

Activity preferences from history:
- Soothing activities that helped: {soothing_activities[:3] if soothing_activities else "none"}
- Activities to avoid (triggers/dislikes): {avoid_activities[:3] if avoid_activities else "none"}

Relevant knowledge:
{knowledge_str}
IMPORTANT:
1. Design routine to finish by the target bedtime
2. Include {wind_down_minutes} minutes of wind-down activities before sleep
3. Prefer soothing activities that have worked before
4. AVOID known trigger activities or dislikes
5. Adjust routine based on time context (abbreviated if near bedtime, relaxed if weekend){variety_note}{feedback_instructions}
{kg_note}{cd_note}
Create a helpful routine guide."""

            synthesis_result = run_synthesis_routed(
                intent="routines",
                user_prompt=synthesis_user,
                system=synthesis_system,
                user_id=user_id,
                max_tokens=800,
            )

            # Check similarity with recent artifacts
            if recent_texts:
                router = ModelRouter()
                similarity_score = await self._check_similarity_with_recent(
                    synthesis_result["text"],
                    recent_texts,
                    router,
                )

                # If sufficiently different, we're done
                if similarity_score < SIMILARITY_THRESHOLD:
                    break
            else:
                break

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

        # Extract structured steps for Run Mode (Step 42)
        routine_text = synthesis_result["text"]
        steps = _extract_steps_from_text(routine_text)
        total_duration = _estimate_total_duration(steps)

        return {
            "text": routine_text,
            "steps": steps,
            "total_duration_minutes": total_duration,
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
                "similarity_score": round(similarity_score, 3),
                "similarity_threshold": SIMILARITY_THRESHOLD,
                "num_variety_attempts": attempt + 1,
                "num_steps": len(steps),
            },
        }

    async def run_streaming(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
        """
        Execute streaming routine planning workflow.

        Yields tokens as they're generated for real-time streaming to client.
        Planning and RAG phases are non-streaming, only synthesis streams.

        Yields:
            Tuple of (token_text, final_result_or_none)
            - During streaming: (token, None)
            - At end: ("", {text, usage, cost_usd, meta})
        """
        # Extract household info from profile (same as run())
        household = profile.get("household") or {}
        schedule = profile.get("schedule") or {}

        kids = household.get("kids") or []
        child_ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]

        bedtime_prefs = schedule.get("bedtime") or {}
        weekday_bedtime = bedtime_prefs.get("weekday") or ""
        weekend_bedtime = bedtime_prefs.get("weekend") or ""
        wind_down_minutes = bedtime_prefs.get("wind_down_minutes") or 0

        children = household.get("children") or []
        if not child_ages and children:
            child_ages = [child.get("age") for child in children if child.get("age")]

        memories = context.get("memories", [])
        soothing_activities = []
        avoid_activities = []
        for mem in memories:
            val = mem.get("value", {})
            if isinstance(val, dict) and val.get("domain") == "routines":
                sentiment = val.get("sentiment", "")
                activity = val.get("activity", "")
                if sentiment == "like" and activity:
                    soothing_activities.append(activity)
                elif sentiment == "dislike" and activity:
                    avoid_activities.append(activity)
                if val.get("avoid", False) and activity:
                    avoid_activities.append(activity)

        # Step 44: Extract time context for time-aware routine planning (streaming)
        time_ctx = context.get("time", {})
        time_hints = build_time_hints_for_routines(time_ctx)
        time_aware_prompt = "\n".join(time_hints) if time_hints else ""

        # M1.4: Extract feedback instructions from context
        feedback_instructions = ""
        if context.get("feedback_instructions"):
            feedback_instructions = f"\n\nIMPORTANT - User Feedback to Incorporate:\nThe user has given feedback on previous routines. Please adjust accordingly:\n{context['feedback_instructions']}"

        # Phase 1: Planning (non-streaming)
        planning_system = """You are a routine planning assistant.
Analyze the user's request and determine what type of routine they need.

Return ONLY a JSON object with this structure:
{
    "routine_type": "bedtime|morning|nap|other",
    "age_range": "0-2|3-5|6-12",
    "search_query": "brief search terms for routine knowledge"
}"""

        planning_user = f"""User request: {prompt}

{time_aware_prompt}

Children ages: {child_ages if child_ages else "not specified"}
Bedtime schedule:
- Weekday bedtime: {weekday_bedtime if weekday_bedtime else "not specified"}
- Weekend bedtime: {weekend_bedtime if weekend_bedtime else "not specified"}
- Wind-down time: {wind_down_minutes} minutes

Routine preferences from history:
- Soothing activities that helped: {soothing_activities[:5] if soothing_activities else "none recorded"}
- Activities to avoid: {avoid_activities[:5] if avoid_activities else "none recorded"}

Determine the routine type and search query."""

        planning_result = run_planner_routed(
            intent="routines",
            user_prompt=planning_user,
            system=planning_system,
            user_id=user_id,
            max_tokens=200,
        )

        try:
            plan = json.loads(planning_result["text"])
            if not isinstance(plan, dict):
                raise ValueError("LLM returned non-dict JSON")
            routine_type = plan.get("routine_type", "bedtime")
            age_range = plan.get("age_range", "3-5")
            search_query = plan.get("search_query", prompt)
        except (json.JSONDecodeError, ValueError, AttributeError):
            routine_type = "bedtime"
            age_range = "3-5"
            search_query = prompt

        # Phase 2: RAG (non-streaming)
        knowledge = await embed_and_retrieve(
            query=search_query,
            k=4,
            domain="routines",
        )

        knowledge_snippets = []
        for item in knowledge[:3]:
            content = item.get("content", "")
            knowledge_snippets.append(content[:200] + "...")

        today = date.today().strftime("%B %d, %Y")

        # Build synthesis prompt
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a caring parenting assistant.
Create a warm, practical daily routine guide based on the user's request and knowledge base.

Include:
- Brief introduction
- Step-by-step routine (5-8 steps)
- Tips for consistency and success
- Encouragement for the parent

Keep it age-appropriate, calm, and screen-free.{lang_instruction}"""

        knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

        # Step 44: Add time context to streaming synthesis
        time_of_day = time_ctx.get("time_of_day", {})
        day_type = time_ctx.get("day_type", {})
        user_schedule = time_ctx.get("user_schedule", {})
        bedtime_countdown = user_schedule.get("bedtime", {})

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        # M4.3: Build cross-domain context note
        _cd = ""
        cross_domain = context.get("cross_domain", {})
        if cross_domain.get("cross_domain_prompt"):
            _cd = f"\nCROSS-DOMAIN CONTEXT (meal timing and chore data that affects routines):\n{cross_domain['cross_domain_prompt']}\n"

        synthesis_user = f"""Today's date: {today}
Current time: {time_of_day.get('label', '')} ({time_of_day.get('description', '')})
Day type: {day_type.get('day_label', '')}

{time_aware_prompt}

User request: {prompt}

Routine type: {routine_type}
Child ages: {child_ages if child_ages else "general"}

Schedule context:
- Weekday bedtime: {weekday_bedtime if weekday_bedtime else "not specified"}
- Weekend bedtime: {weekend_bedtime if weekend_bedtime else "not specified"}
- Wind-down time: {wind_down_minutes} minutes before bedtime
- Minutes until bedtime: {bedtime_countdown.get('minutes_until_bedtime', 'unknown')}

Activity preferences from history:
- Soothing activities that helped: {soothing_activities[:3] if soothing_activities else "none"}
- Activities to avoid (triggers/dislikes): {avoid_activities[:3] if avoid_activities else "none"}

Relevant knowledge:
{knowledge_str}
IMPORTANT:
1. Design routine to finish by the target bedtime
2. Include {wind_down_minutes} minutes of wind-down activities before sleep
3. Prefer soothing activities that have worked before
4. AVOID known trigger activities or dislikes
5. Adjust routine based on time context (abbreviated if near bedtime, relaxed if weekend){feedback_instructions}
{kg_note}{_cd}
Create a helpful routine guide."""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        model = choose_model("synthesis", "routines", synthesis_user)

        # Phase 3: Streaming synthesis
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

        planning_meta = planning_result.get("meta", {})

        # Extract structured steps for Run Mode (Step 42)
        steps = _extract_steps_from_text(full_text)
        total_duration = _estimate_total_duration(steps)

        yield ("", {
            "text": full_text,
            "steps": steps,
            "total_duration_minutes": total_duration,
            "usage": total_usage,
            "cost_usd": total_cost,
            "meta": {
                "routine_type": routine_type,
                "age_range": age_range,
                "search_query": search_query,
                "num_knowledge_items": len(knowledge),
                "planning_model": planning_meta.get("routed_model"),
                "planning_cache_hit": planning_meta.get("cache_hit", False),
                "synthesis_model": model,
                "streaming": True,
                "num_steps": len(steps),
            },
        })

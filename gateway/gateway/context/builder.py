from sqlalchemy.orm import Session
from typing import Any, Dict, Optional
from gateway.db import models
from gateway.store.profile import get_or_create_profile, query_memories
from gateway.store.feedback import get_user_feedback_stats
from gateway.services.time_context import get_time_context, interpret_temporal_reference
from gateway.services.knowledge_graph import get_graph_context
from gateway.context.cross_domain import build_cross_domain_context

def build_context(
    db: Session,
    user_id: int,
    domains: list[str] | None = None,
    prompt: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build context from user profile, memories, temporal awareness, and household preferences.

    Step 17: Enhanced with personalization layer:
    - User profile (consent, household, pantry, schedule, preferences)
    - Recent memories (facts, preferences, interactions, summaries)
    - Legacy household prefs (backwards compatible)

    Step 31: Normalized profile structure + domain-scoped memories:
    - Canonical profile structure with guaranteed keys
    - Domain-scoped memory filtering (e.g., "meals/", "routines/")

    Step 44: Time-aware context:
    - Time of day (morning, afternoon, evening, night)
    - Day type (weekday, weekend, holiday)
    - Season and meal timing context
    - Temporal reference interpretation ("tonight", "this weekend")

    Args:
        db: Database session
        user_id: User ID
        domains: Optional list of domains to filter memories
        prompt: Optional user prompt for temporal reference interpretation
    """
    context: Dict[str, Any] = {
        "user_id": user_id,
        "profile": {},
        "domains": domains or [],
        "memories": []
    }

    # Load user profile from personalization layer
    try:
        prof = get_or_create_profile(user_id)

        # Check consent before loading AI-enhanced data
        if prof.get("consent_ai", True):
            # Step 31: Normalize profile structure with canonical keys
            household = prof.get("household", {})
            preferences = prof.get("preferences", {})
            schedule = prof.get("schedule", {})

            # Ensure canonical household structure
            kids = household.get("kids", [])
            # Normalize kids to have age_years (and optional bedtime)
            normalized_kids = []
            for kid in kids:
                normalized_kid = kid.copy() if isinstance(kid, dict) else {}
                # Ensure age_years exists (convert from age if needed)
                if "age_years" not in normalized_kid and "age" in normalized_kid:
                    normalized_kid["age_years"] = normalized_kid["age"]
                normalized_kids.append(normalized_kid)

            # Ensure canonical preferences.diet structure
            diet = preferences.get("diet", {})
            normalized_diet = {
                "allergies": diet.get("allergies", []),
                "avoid_ingredients": diet.get("avoid_ingredients", []),
                "preferred_cuisines": diet.get("preferred_cuisines", []),
                "diet_style": diet.get("diet_style", ""),
            }

            # Ensure canonical schedule.bedtime structure
            bedtime = schedule.get("bedtime", {})
            normalized_bedtime = {
                "weekday": bedtime.get("weekday", ""),
                "weekend": bedtime.get("weekend", ""),
                "wind_down_minutes": bedtime.get("wind_down_minutes", 0),
            }

            # Merge profile fields into context with normalized structures
            context["profile"].update({
                "household": {
                    **household,
                    "kids": normalized_kids,
                },
                "pantry": prof.get("pantry", {}),
                "schedule": {
                    **schedule,
                    "bedtime": normalized_bedtime,
                },
                "preferences": {
                    **preferences,
                    "diet": normalized_diet,
                },
            })

            # Step 31: Load domain-scoped memories
            try:
                # If domains specified, filter memories by key_prefix
                if domains:
                    all_memories = []
                    for domain in domains:
                        domain_memories = query_memories(
                            user_id,
                            kinds=["fact", "preference", "summary"],
                            key_prefix=f"{domain}/",
                            include_expired=False,
                            limit=20
                        )
                        all_memories.extend(domain_memories)

                    # Deduplicate by id (in case of overlap)
                    seen_ids = set()
                    unique_memories = []
                    for m in all_memories:
                        if m["id"] not in seen_ids:
                            seen_ids.add(m["id"])
                            unique_memories.append(m)

                    memories = unique_memories[:20]  # Limit to 20 total
                else:
                    # No domain filter - load recent memories as before
                    memories = query_memories(
                        user_id,
                        kinds=["fact", "preference", "summary"],
                        include_expired=False,
                        limit=20
                    )

                context["memories"] = [
                    {
                        "kind": m["kind"],
                        "key": m.get("key"),
                        "value": m["value"],
                        "created_at": m["created_at"]
                    }
                    for m in memories
                ]
            except Exception:
                # Don't fail if memory loading fails
                pass

            # Step 44: Add time context
            try:
                # Get user's timezone from profile (default to US Eastern)
                user_timezone = preferences.get("timezone", "America/New_York")
                user_schedule = schedule

                # Build time context
                time_ctx = get_time_context(
                    user_timezone=user_timezone,
                    user_schedule=user_schedule,
                )
                context["time"] = time_ctx

                # Interpret temporal references in prompt
                if prompt:
                    temporal = interpret_temporal_reference(prompt, time_ctx)
                    context["temporal_reference"] = temporal
            except Exception:
                # Don't fail if time context fails - add basic context
                try:
                    context["time"] = get_time_context()
                except Exception:
                    pass

    except Exception:
        # Don't fail if profile loading fails - continue with legacy household
        # Still try to add basic time context
        try:
            context["time"] = get_time_context()
        except Exception:
            pass

    # M3.5: Language preference from profile (can be overridden by Accept-Language header)
    try:
        lang = context["profile"].get("preferences", {}).get("language", "en")
        context["language"] = lang
    except Exception:
        context["language"] = "en"

    # M4.1: Inject family knowledge graph context
    try:
        domain = domains[0] if domains else None
        family_knowledge = get_graph_context(user_id, domain=domain, limit=15)
        if family_knowledge:
            context["family_knowledge"] = family_knowledge
    except Exception:
        pass  # Don't fail if knowledge graph loading fails

    # M4.3: Build cross-domain context for agent awareness
    try:
        cross_domain = build_cross_domain_context(
            user_id=user_id,
            profile=context.get("profile", {}),
            time_ctx=context.get("time"),
        )
        if cross_domain.get("cross_domain_prompt"):
            context["cross_domain"] = cross_domain
    except Exception:
        pass  # Don't fail if cross-domain context fails

    # Legacy: Load household preferences for backwards compatibility
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    if h and h.prefs:
        # Merge legacy household prefs (don't override new profile data)
        for k, v in h.prefs.items():
            if k not in context["profile"]:
                context["profile"][k] = v

    # Load feedback signals for personalization
    try:
        feedback_stats = get_user_feedback_stats(user_id)
        context["feedback"] = {
            "common_issues": feedback_stats.get("common_issues", []),
            "common_strengths": feedback_stats.get("common_strengths", []),
        }

        # Add domain-specific feedback if filtering by domain
        if domains:
            domain_feedback = {}
            for domain in domains:
                intent = {
                    "meals": "meal_planning",
                    "routines": "routines",
                    "chores": "chores"
                }.get(domain)
                if intent and intent in feedback_stats.get("by_intent", {}):
                    domain_feedback[domain] = feedback_stats["by_intent"][intent]
            context["feedback"]["by_domain"] = domain_feedback
    except Exception:
        # Don't fail if feedback loading fails
        context["feedback"] = {"common_issues": [], "common_strengths": []}

    # Load actionable feedback memories for prompt injection
    try:
        # Map domains to feedback memory key prefixes
        domain_to_prefix = {
            "meals": "meal_",
            "routines": "routine_",
            "chores": "chore_",
        }
        feedback_prefixes = []
        if domains:
            for domain in domains:
                prefix = domain_to_prefix.get(domain)
                if prefix:
                    feedback_prefixes.append(prefix)
        else:
            feedback_prefixes = list(domain_to_prefix.values())

        feedback_memories = []
        for prefix in feedback_prefixes:
            mems = query_memories(
                user_id,
                kinds=["feedback"],
                key_prefix=prefix,
                include_expired=False,
                limit=5,
            )
            feedback_memories.extend(mems)

        # Deduplicate by id and limit to 5
        seen_ids = set()
        unique_feedback = []
        for m in feedback_memories:
            if m["id"] not in seen_ids:
                seen_ids.add(m["id"])
                unique_feedback.append(m)
        unique_feedback = unique_feedback[:5]

        # Format as actionable instructions for agents
        if unique_feedback:
            instructions = []
            for mem in unique_feedback:
                val = mem.get("value", {})
                if isinstance(val, dict):
                    instruction = val.get("instruction")
                    comment = val.get("comment")
                    if instruction:
                        instructions.append(f"- {instruction}")
                    elif comment:
                        instructions.append(f"- User comment: {comment}")
            if instructions:
                context["feedback_instructions"] = "\n".join(instructions)
    except Exception:
        # Don't fail if feedback memory loading fails
        pass

    return context

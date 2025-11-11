from sqlalchemy.orm import Session
from typing import Any, Dict
from gateway.db import models
from gateway.store.profile import get_or_create_profile, query_memories

def build_context(db: Session, user_id: int, domains: list[str] | None = None) -> Dict[str, Any]:
    """
    Build context from user profile, memories, and household preferences.

    Step 17: Enhanced with personalization layer:
    - User profile (consent, household, pantry, schedule, preferences)
    - Recent memories (facts, preferences, interactions, summaries)
    - Legacy household prefs (backwards compatible)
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
            # Merge profile fields into context
            context["profile"].update({
                "household": prof.get("household", {}),
                "pantry": prof.get("pantry", {}),
                "schedule": prof.get("schedule", {}),
                "preferences": prof.get("preferences", {}),
            })

            # Load recent memories (limit to 20 most recent)
            try:
                memories = query_memories(
                    user_id,
                    kinds=["fact", "preference", "summary"],
                    include_expired=False,
                    limit=20
                )
                context["memories"] = [
                    {
                        "kind": m["kind"],
                        "value": m["value"],
                        "created_at": m["created_at"]
                    }
                    for m in memories
                ]
            except Exception:
                # Don't fail if memory loading fails
                pass
    except Exception:
        # Don't fail if profile loading fails - continue with legacy household
        pass

    # Legacy: Load household preferences for backwards compatibility
    h = (db.query(models.Household)
            .filter(models.Household.user_id == user_id)
            .one_or_none())
    if h and h.prefs:
        # Merge legacy household prefs (don't override new profile data)
        for k, v in h.prefs.items():
            if k not in context["profile"]:
                context["profile"][k] = v

    return context

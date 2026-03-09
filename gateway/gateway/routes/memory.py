"""Memory and profile API routes.

Provides endpoints for managing user profiles and long-term memories.
Includes consent gates and authentication.

Step 40: Added onboarding completion tracking with metrics.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from gateway.auth.dependencies import get_current_user
from gateway.store.profile import (
    get_or_create_profile,
    update_profile,
    upsert_memory,
    query_memories,
    delete_memory,
)
from gateway.observability.metrics import (
    onboarding_completed_total,
)
from gateway.observability.logging import get_logger
from gateway.services import analytics

logger = get_logger(__name__)

router = APIRouter()


# -------- Schemas --------

class ProfilePatch(BaseModel):
    """Partial profile update."""
    consent_ai: Optional[bool] = None
    consent_analytics: Optional[bool] = None
    household: Optional[Dict[str, Any]] = None
    pantry: Optional[Dict[str, Any]] = None
    schedule: Optional[Dict[str, Any]] = None
    preferences: Optional[Dict[str, Any]] = None


class MemoryUpsert(BaseModel):
    """Memory creation/update request."""
    kind: str = Field(..., pattern="^(fact|preference|interaction|summary)$")
    key: Optional[str] = None
    value: Dict[str, Any]
    ttl_days: Optional[int] = None


class MemoryQuery(BaseModel):
    """Memory query filters."""
    kinds: Optional[List[str]] = None
    key_prefix: Optional[str] = None
    include_expired: bool = False
    limit: int = Field(default=100, le=500)


# -------- Endpoints --------

@router.get("/profile")
def api_get_profile(user_id: int = Depends(get_current_user)):
    """Get or create user profile."""
    return get_or_create_profile(user_id)


@router.patch("/profile")
def api_patch_profile(
    patch: ProfilePatch,
    user_id: int = Depends(get_current_user)
):
    """Update user profile with partial data.

    Step 40: Tracks onboarding completion metrics when preferences.onboarding_completed
    transitions from false to true.
    """
    # Get current profile to check onboarding state before update
    current_profile = get_or_create_profile(user_id)
    was_onboarded = current_profile.get("preferences", {}).get("onboarding_completed", False)

    # Perform the update
    prof = update_profile(user_id, patch.model_dump(exclude_none=True))

    # Check if onboarding just completed
    new_preferences = prof.get("preferences", {})
    is_now_onboarded = new_preferences.get("onboarding_completed", False)

    if not was_onboarded and is_now_onboarded:
        # Onboarding just completed - increment metric
        beta_cohort = new_preferences.get("beta_cohort", "unknown")
        onboarding_completed_total.labels(beta_cohort=beta_cohort).inc()
        logger.info(f"User {user_id} completed onboarding (cohort: {beta_cohort})")

        # Analytics
        kids = prof.get("household", {}).get("kids", [])
        has_allergies = any(
            k.get("dietary_restrictions") for k in kids
        )
        analytics.capture(user_id, "onboarding_completed", {
            "kids_count": len(kids),
            "has_allergies": has_allergies,
        })

    return prof


@router.post("/upsert")
def api_upsert_memory(
    mem: MemoryUpsert,
    user_id: int = Depends(get_current_user)
):
    """Insert or update a memory.

    Checks consent_ai before allowing memory writes.
    """
    # Consent gate
    prof = get_or_create_profile(user_id)
    if mem.kind in ("interaction", "summary", "fact", "preference") and not prof["consent_ai"]:
        raise HTTPException(
            status_code=403,
            detail="AI memory write disabled by user consent"
        )

    mid = upsert_memory(user_id, mem.kind, mem.key, mem.value, mem.ttl_days)
    return {"ok": True, "id": mid}


@router.post("/query")
def api_query_memories(
    q: MemoryQuery,
    user_id: int = Depends(get_current_user)
):
    """Query user memories with optional filters."""
    items = query_memories(
        user_id,
        kinds=q.kinds,
        key_prefix=q.key_prefix,
        include_expired=q.include_expired,
        limit=q.limit
    )
    return {"items": items}


@router.delete("/delete/{mem_id}")
def api_delete_memory(
    mem_id: int,
    user_id: int = Depends(get_current_user)
):
    """Delete a memory by ID (only if owned by user)."""
    ok = delete_memory(user_id, mem_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found or not owned by user")
    return {"ok": True}

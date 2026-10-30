"""Grocery session API endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from gateway.auth.dependencies import get_current_user
from gateway.services import analytics
from gateway.services.meal_plans import StructuredMealPlan, saved_plan_shopping_items
from gateway.store.artifacts import get_artifact
from gateway.store.grocery_sessions import (
    ActiveSessionExists,
    abandon_session,
    check_item,
    complete_session,
    create_grocery_session,
    get_active_session,
    get_session,
    get_shopping_stats,
    skip_item,
)
from gateway.store.profile import get_or_create_profile

router = APIRouter(prefix="/grocery-sessions", tags=["grocery"])


# Request/Response Models

class GroceryItem(BaseModel):
    name: str
    aisle: Optional[str] = "Other"
    quantity: Optional[float] = Field(None, gt=0, allow_inf_nan=False)
    unit: Optional[str] = ""


class CreateSessionRequest(BaseModel):
    items: List[GroceryItem]
    artifact_id: Optional[int] = None
    auto_add_to_pantry: bool = True
    store_name: Optional[str] = None
    use_pantry: bool = False


class CheckItemRequest(BaseModel):
    item_name: str
    unit: str | None = None
    checked: bool = True


class SkipItemRequest(BaseModel):
    item_name: str
    unit: str | None = None


class CompleteSessionRequest(BaseModel):
    notes: Optional[str] = Field(None, max_length=500)


# Endpoints

@router.post("/start")
async def start_session(
    req: CreateSessionRequest,
    user_id: int = Depends(get_current_user),
):
    """
    Start a new grocery shopping session.

    Returns the session_id and initial item list.
    """
    items = [item.model_dump() for item in req.items]
    if req.artifact_id is not None:
        artifact = get_artifact(req.artifact_id, user_id)
        if not artifact:
            raise HTTPException(status_code=404, detail="Saved plan not found")
        try:
            payload = artifact.get("payload")
            if not isinstance(payload, dict):
                raise TypeError("Saved plan payload is unavailable")
            plan = StructuredMealPlan.model_validate(payload.get("meal_plan"))
            items = saved_plan_shopping_items(plan, get_or_create_profile(user_id), req.use_pantry)
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=400, detail="This saved plan needs review with your current household settings. Generate a new plan before shopping.") from exc

    # Preserve checked items on a matching trip, after checking current exclusions.
    active = get_active_session(user_id)
    if active:
        if req.artifact_id is not None and active.get("artifact_id") == req.artifact_id:
            return active
        return {
            "error": "active_session_exists",
            "message": "You have an active shopping session. Complete or abandon it first.",
            "active_session": active,
        }

    try:
        session_id = create_grocery_session(
            user_id=user_id, items=items, artifact_id=req.artifact_id,
            auto_add_to_pantry=req.auto_add_to_pantry, store_name=req.store_name,
        )
    except ActiveSessionExists as exc:
        return {"error": "active_session_exists",
                "message": "You have an active shopping session. Complete or abandon it first.",
                "active_session": get_session(exc.session_id, user_id)}

    if session_id is None:
        raise HTTPException(status_code=500, detail="Failed to create session")

    session = get_session(session_id, user_id)
    return session


@router.get("/active")
async def get_active(
    user_id: int = Depends(get_current_user),
):
    """Get the user's currently active grocery session."""
    active = get_active_session(user_id)
    return {"has_active_session": active is not None, "session": active}


@router.get("/stats/summary")
async def get_stats(
    days: int = 30,
    user_id: int = Depends(get_current_user),
):
    """Get shopping statistics."""
    return get_shopping_stats(user_id, days)


@router.get("/{session_id}")
async def get_session_by_id(
    session_id: int,
    user_id: int = Depends(get_current_user),
):
    """Get a specific grocery session."""
    session = get_session(session_id, user_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.post("/{session_id}/check")
async def check_grocery_item(
    session_id: int,
    req: CheckItemRequest,
    user_id: int = Depends(get_current_user),
):
    """
    Check or uncheck a grocery item.

    Returns updated progress info.
    """
    result = check_item(
        session_id=session_id,
        user_id=user_id,
        item_name=req.item_name,
        checked=req.checked,
        unit=req.unit,
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@router.post("/{session_id}/skip")
async def skip_grocery_item(
    session_id: int,
    req: SkipItemRequest,
    user_id: int = Depends(get_current_user),
):
    """Mark an item as skipped (not available or decided not to buy)."""
    result = skip_item(
        session_id=session_id,
        user_id=user_id,
        item_name=req.item_name,
        unit=req.unit,
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@router.post("/{session_id}/complete")
async def complete_grocery_session(
    session_id: int,
    req: CompleteSessionRequest = None,
    user_id: int = Depends(get_current_user),
):
    """
    Complete a grocery session.

    If auto_add_to_pantry is enabled, checked items are added to pantry.
    """
    try:
        result = complete_session(
            session_id=session_id, user_id=user_id, notes=req.notes if req else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    analytics.capture(user_id, "grocery_session_completed", {
        "session_id": session_id,
        "items_checked": result.get("items_checked"),
        "items_total": result.get("items_total"),
    })

    return result


@router.post("/{session_id}/abandon")
async def abandon_grocery_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
):
    """Abandon a grocery session without completing."""
    result = abandon_session(session_id, user_id)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result

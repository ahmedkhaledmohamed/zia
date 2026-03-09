"""Grocery session API endpoints."""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from gateway.auth.dependencies import get_current_user
from gateway.store.grocery_sessions import (
    create_grocery_session,
    get_session,
    get_active_session,
    check_item,
    skip_item,
    complete_session,
    abandon_session,
    get_shopping_stats,
)
from gateway.services import analytics

router = APIRouter(prefix="/grocery-sessions", tags=["grocery"])


# Request/Response Models

class GroceryItem(BaseModel):
    name: str
    aisle: Optional[str] = "Other"
    quantity: Optional[int] = 1
    unit: Optional[str] = ""


class CreateSessionRequest(BaseModel):
    items: List[GroceryItem]
    artifact_id: Optional[int] = None
    auto_add_to_pantry: bool = True
    store_name: Optional[str] = None


class CheckItemRequest(BaseModel):
    item_name: str
    checked: bool = True


class SkipItemRequest(BaseModel):
    item_name: str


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
    # Check for existing active session
    active = get_active_session(user_id)
    if active:
        return {
            "error": "active_session_exists",
            "message": "You have an active shopping session. Complete or abandon it first.",
            "active_session": active,
        }

    items = [item.model_dump() for item in req.items]
    session_id = create_grocery_session(
        user_id=user_id,
        items=items,
        artifact_id=req.artifact_id,
        auto_add_to_pantry=req.auto_add_to_pantry,
        store_name=req.store_name,
    )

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
    result = complete_session(
        session_id=session_id,
        user_id=user_id,
        notes=req.notes if req else None,
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    analytics.capture(user_id, "grocery_session_completed", {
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

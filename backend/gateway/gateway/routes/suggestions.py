"""
Suggestions API Route - Step 45 + Step 3 Enhancements

Endpoints for fetching and managing proactive suggestions.
Includes dismiss/accept functionality for tracking user interactions.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from typing import List, Optional
from pydantic import BaseModel

from gateway.auth.dependencies import get_current_user
from gateway.deps import DBSession
from gateway.services.suggestions import (
    generate_suggestions,
    get_suggestion_for_mode,
    dismiss_suggestion,
    accept_suggestion,
)
from gateway.services import analytics


router = APIRouter(prefix="/suggestions", tags=["suggestions"])


class SuggestionResponse(BaseModel):
    """Response model for a single suggestion."""
    id: str
    type: str
    title: str
    description: str
    icon: str
    color: str
    action_label: str
    deep_link: str
    priority: int
    context: dict
    # M4.2: New fields for Proactive AI v2
    context_reason: str = ""
    relevance_score: float = 0.0
    card_variant: str = "action"


class SuggestionsListResponse(BaseModel):
    """Response model for list of suggestions."""
    suggestions: List[SuggestionResponse]
    count: int


class DismissRequest(BaseModel):
    """Request to dismiss a suggestion."""
    suggestion_id: str


@router.get("", response_model=SuggestionsListResponse)
async def get_suggestions(
    db: DBSession,
    user_id: int = Depends(get_current_user),
    timezone: Optional[str] = Query(None, description="User's timezone (e.g., America/New_York)"),
    limit: int = Query(3, ge=1, le=5, description="Maximum number of suggestions"),
    calendar_context: Optional[str] = Query(None, description="M4.2: JSON array of calendar events"),
    strategy: Optional[str] = Query(None, description="M4.2: Suggestion strategy (aggressive/conservative/control)"),
):
    """
    Get proactive suggestions for the authenticated user.

    Returns contextual, time-aware suggestions based on:
    - Current time of day and day type
    - User's profile and preferences
    - Recent artifacts (meal plans, routines, chores)
    - Historical patterns
    - Family knowledge graph (M4.2)
    - Usage patterns and calendar events (M4.2)

    Suggestions are ranked by relevance score (highest first).
    Dismissed suggestions are filtered out for 7 days.
    """
    suggestions = generate_suggestions(
        user_id=user_id,
        timezone=timezone,
        limit=limit,
        db=db,
        calendar_context=calendar_context,
        strategy=strategy,
    )

    # M4.2: Track suggestion_shown events
    for s in suggestions:
        analytics.capture(user_id, "suggestion_shown", {
            "suggestion_id": s.get("id"),
            "suggestion_type": s.get("type"),
            "relevance_score": s.get("relevance_score", 0),
            "strategy": strategy or "default",
            "placement": "home",
        })

    return SuggestionsListResponse(
        suggestions=[SuggestionResponse(**s) for s in suggestions],
        count=len(suggestions),
    )


@router.get("/for-mode", response_model=Optional[SuggestionResponse])
async def get_suggestion_by_mode(
    db: DBSession,
    mode: str = Query(..., description="Mode to get suggestion for (meals, routines, chores, groceries)"),
    user_id: int = Depends(get_current_user),
    timezone: Optional[str] = Query(None, description="User's timezone"),
):
    """
    Get a single targeted suggestion for a specific mode.

    Useful for showing contextual suggestions within feature screens.
    """
    suggestion = get_suggestion_for_mode(
        mode=mode,
        user_id=user_id,
        timezone=timezone,
        db=db,
    )

    if suggestion:
        return SuggestionResponse(**suggestion)
    return None


@router.post("/dismiss")
async def dismiss_suggestion_endpoint(
    request: DismissRequest,
    db: DBSession,
    user_id: int = Depends(get_current_user),
):
    """
    Dismiss a suggestion so it won't be shown again.

    Dismissed suggestions are hidden for 7 days.
    """
    success = dismiss_suggestion(db, user_id, request.suggestion_id)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to dismiss suggestion")

    analytics.capture(user_id, "suggestion_dismissed", {
        "suggestion_type": request.suggestion_id,
    })

    return {"status": "dismissed", "suggestion_id": request.suggestion_id}


@router.post("/{suggestion_id}/accept")
async def accept_suggestion_endpoint(
    suggestion_id: str,
    db: DBSession,
    user_id: int = Depends(get_current_user),
):
    """
    Mark a suggestion as accepted.

    This helps improve future suggestions by learning what resonates.
    The actual action (starting a chat, etc.) is handled by the client.
    """
    success = accept_suggestion(db, user_id, suggestion_id)

    analytics.capture(user_id, "suggestion_accepted", {
        "suggestion_type": suggestion_id,
    })

    return {
        "status": "accepted",
        "suggestion_id": suggestion_id,
        "message": "Suggestion accepted. Use the action_prompt to continue.",
    }

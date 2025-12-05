"""
Suggestions API Route - Step 45

Endpoint for fetching proactive suggestions for the home screen.
"""

from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from pydantic import BaseModel

from gateway.auth.jwt_handler import get_current_user_id
from gateway.services.suggestions import generate_suggestions, get_suggestion_for_mode


router = APIRouter(prefix="/suggestions", tags=["suggestions"])


class SuggestionResponse(BaseModel):
    """Response model for a single suggestion."""
    type: str
    title: str
    description: str
    icon: str
    color: str
    action_label: str
    deep_link: str
    priority: int
    context: dict


class SuggestionsListResponse(BaseModel):
    """Response model for list of suggestions."""
    suggestions: List[SuggestionResponse]


@router.get("", response_model=SuggestionsListResponse)
async def get_suggestions(
    user_id: int = Depends(get_current_user_id),
    timezone: Optional[str] = Query(None, description="User's timezone (e.g., America/New_York)"),
    limit: int = Query(3, ge=1, le=5, description="Maximum number of suggestions"),
):
    """
    Get proactive suggestions for the authenticated user.

    Returns contextual, time-aware suggestions based on:
    - Current time of day and day type
    - User's profile and preferences
    - Recent artifacts (meal plans, routines, chores)
    - Historical patterns

    Suggestions are sorted by priority (highest first).
    """
    suggestions = generate_suggestions(
        user_id=user_id,
        timezone=timezone,
        limit=limit,
    )

    return SuggestionsListResponse(
        suggestions=[SuggestionResponse(**s) for s in suggestions]
    )


@router.get("/for-mode", response_model=Optional[SuggestionResponse])
async def get_suggestion_by_mode(
    mode: str = Query(..., description="Mode to get suggestion for (meals, routines, chores, groceries)"),
    user_id: int = Depends(get_current_user_id),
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
    )

    if suggestion:
        return SuggestionResponse(**suggestion)
    return None

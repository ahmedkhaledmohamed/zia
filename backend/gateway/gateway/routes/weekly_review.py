"""Weekly Review API Routes

Endpoints for generating and retrieving weekly family reviews.

Step 4 Implementation.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from gateway.auth.dependencies import get_current_user
from gateway.context.builder import build_context
from gateway.db.session import SessionLocal
from gateway.agents.weekly_review_agent import WeeklyReviewAgent
from gateway.services.trend_analysis import TrendAnalysis


router = APIRouter(prefix="/review", tags=["review"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -------- Schemas --------

class WeeklyStatsOut(BaseModel):
    """Weekly statistics."""
    routines_completed: int
    routines_total: int
    avg_bedtime: Optional[str]
    streak_days: int
    meals_planned: int
    meals_this_week: List[str]
    grocery_trips: int
    chores_completed: int
    chores_total: int


class WeeklyReviewResponse(BaseModel):
    """Weekly review response."""
    text: str
    stats: WeeklyStatsOut
    week_start: str
    week_end: str
    generated_at: str


class GenerateReviewRequest(BaseModel):
    """Request to generate a weekly review."""
    focus: Optional[str] = None  # Optional focus area


# -------- Endpoints --------

@router.get("/weekly", response_model=WeeklyReviewResponse)
async def get_weekly_review(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Generate a weekly review for the authenticated user.

    Analyzes the past week's activities and generates a personalized
    summary with wins, patterns, and suggestions.

    This endpoint is designed to be called on Sunday evenings or
    Monday mornings to reflect on the past week.
    """
    # Build context
    context = build_context(db=db, user_id=user_id)
    profile = context.get("profile", {})

    # Generate review
    agent = WeeklyReviewAgent()
    result = await agent.run(
        user_id=user_id,
        prompt="",
        profile=profile,
        context=context,
        db=db,
    )

    meta = result.get("meta", {})
    stats = meta.get("stats", {})

    return WeeklyReviewResponse(
        text=result["text"],
        stats=WeeklyStatsOut(**stats),
        week_start=meta.get("week_start", ""),
        week_end=meta.get("week_end", ""),
        generated_at=datetime.utcnow().isoformat(),
    )


@router.post("/weekly/generate", response_model=WeeklyReviewResponse)
async def generate_weekly_review(
    request: GenerateReviewRequest = None,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Generate a fresh weekly review with optional focus area.

    Use this endpoint to regenerate or customize the review.

    Args:
        focus: Optional focus area like "bedtime" or "meals"
    """
    context = build_context(db=db, user_id=user_id)
    profile = context.get("profile", {})

    focus_prompt = ""
    if request and request.focus:
        focus_prompt = f"Focus especially on: {request.focus}"

    agent = WeeklyReviewAgent()
    result = await agent.run(
        user_id=user_id,
        prompt=focus_prompt,
        profile=profile,
        context=context,
        db=db,
    )

    meta = result.get("meta", {})
    stats = meta.get("stats", {})

    return WeeklyReviewResponse(
        text=result["text"],
        stats=WeeklyStatsOut(**stats),
        week_start=meta.get("week_start", ""),
        week_end=meta.get("week_end", ""),
        generated_at=datetime.utcnow().isoformat(),
    )


@router.get("/insights")
async def get_insights(
    weeks: int = 4,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Multi-week trend analysis with insights and shareable highlights.

    Returns weekly stats across the requested number of weeks,
    trend directions (up/down/flat), human-readable insights,
    and highlight data suitable for sharing.

    Args:
        weeks: Number of weeks to analyze (default 4, max 12)
    """
    weeks = min(max(weeks, 1), 12)
    analysis = TrendAnalysis()
    return analysis.analyze(user_id, db, weeks=weeks)


@router.get("/weekly/stats", response_model=WeeklyStatsOut)
async def get_weekly_stats(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Get just the weekly statistics without LLM-generated text.

    Faster endpoint for displaying stats in widgets or quick views.
    """
    agent = WeeklyReviewAgent()
    stats = agent._gather_week_stats(user_id, db)

    return WeeklyStatsOut(
        routines_completed=stats.routines_completed,
        routines_total=stats.routines_total,
        avg_bedtime=stats.avg_bedtime,
        streak_days=stats.streak_days,
        meals_planned=stats.meals_planned,
        meals_this_week=stats.meals_this_week,
        grocery_trips=stats.grocery_trips,
        chores_completed=stats.chores_completed,
        chores_total=stats.chores_total,
    )

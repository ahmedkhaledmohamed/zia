"""Daily briefing API routes.

Provides endpoints for generating personalized daily briefings
that synthesize meal plans, bedtime routines, and chores.
"""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from typing import Optional

from gateway.auth.dependencies import get_current_user
from gateway.context.builder import build_context
from gateway.db.session import SessionLocal
from gateway.agents.briefing_agent import DailyBriefingAgent

router = APIRouter(prefix="/briefing", tags=["briefing"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -------- Schemas --------

class BriefingRequest(BaseModel):
    """Request for daily briefing."""
    time_of_day: Optional[str] = None  # "morning", "evening", or auto


class NotificationContent(BaseModel):
    """Push notification content."""
    title: str
    body: str


class BriefingResponse(BaseModel):
    """Full daily briefing response."""
    text: str
    briefing_type: str
    has_meal_plan: bool
    has_routine: bool
    has_chores: bool
    notification: NotificationContent


class NotificationTextResponse(BaseModel):
    """Quick notification text response."""
    title: str
    body: str
    briefing_type: str
    has_content: bool


# -------- Endpoints --------

@router.post("/daily", response_model=BriefingResponse)
async def get_daily_briefing(
    request: Request,
    req: BriefingRequest = None,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Generate a personalized daily briefing for the authenticated user.

    Returns both a full text briefing and short notification-ready text.

    Args:
        req: Optional time of day hint (morning/evening)
        user_id: Authenticated user ID

    Returns:
        Full briefing with notification text
    """
    context = build_context(db=db, user_id=user_id)

    # M3.5: Override language from Accept-Language header
    accept_lang = request.headers.get("accept-language", "")
    if accept_lang:
        primary = accept_lang.split(",")[0].split(";")[0].strip().split("-")[0].lower()
        if primary:
            context["language"] = primary
    profile = context.get("profile", {})

    agent = DailyBriefingAgent()
    result = await agent.run(
        user_id=user_id,
        prompt=req.time_of_day if req and req.time_of_day else "",
        profile=profile,
        context=context,
    )

    meta = result.get("meta", {})
    sections = meta.get("sections", {})

    # Generate notification text
    notification = agent.generate_notification_text(
        meta.get("briefing_type", "morning"),
        sections,
    )

    return BriefingResponse(
        text=result["text"],
        briefing_type=meta.get("briefing_type", "morning"),
        has_meal_plan=meta.get("has_meal_plan", False),
        has_routine=meta.get("has_routine", False),
        has_chores=meta.get("has_chores", False),
        notification=NotificationContent(**notification),
    )


@router.get("/notification-text", response_model=NotificationTextResponse)
async def get_notification_text(
    time_of_day: Optional[str] = None,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Get just the notification title/body without full LLM synthesis.

    Faster endpoint for background fetch / scheduled notifications.

    Args:
        time_of_day: Optional time of day (morning/evening)
        user_id: Authenticated user ID

    Returns:
        Notification title and body
    """
    context = build_context(db=db, user_id=user_id)
    profile = context.get("profile", {})

    agent = DailyBriefingAgent()
    sections = agent._gather_briefing_data(user_id, profile, time_of_day or "morning")

    # Determine briefing type
    from datetime import datetime
    hour = datetime.now().hour
    if time_of_day:
        briefing_type = time_of_day
    elif hour < 12:
        briefing_type = "morning"
    elif hour >= 17:
        briefing_type = "evening"
    else:
        briefing_type = "afternoon"

    notification = agent.generate_notification_text(briefing_type, sections)

    return NotificationTextResponse(
        title=notification["title"],
        body=notification["body"],
        briefing_type=briefing_type,
        has_content=bool(sections.get("meals") or sections.get("routine") or sections.get("chores")),
    )

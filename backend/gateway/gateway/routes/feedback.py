"""Feedback API endpoints.

Provides endpoints for submitting thumbs up/down feedback with optional
reason tags and free-text explanations.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Any, Optional, List

from gateway.db.session import SessionLocal
from gateway.db.models import Feedback, RunMetric
from gateway.auth.dependencies import get_current_user
from gateway.store.feedback import (
    submit_feedback as store_submit_feedback,
    get_user_feedback_stats,
    get_feedback_for_artifact,
    REASON_TAGS,
)
from gateway.services import analytics
from gateway.services.feedback_processor import process_feedback, DOMAIN_REASON_TAGS

router = APIRouter(prefix="/feedback", tags=["feedback"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----- Legacy Feedback Models (keep for backward compatibility) -----

class FeedbackIn(BaseModel):
    user_id: int
    run_id: Optional[int] = None
    signal: str = Field(pattern="^(up|down|edit)$")
    comment: Optional[str] = None
    payload: Optional[dict[str, Any]] = None


class FeedbackOut(BaseModel):
    id: int
    user_id: int
    run_id: Optional[int]
    signal: str
    comment: Optional[str]
    payload: Optional[dict[str, Any]]

    class Config:
        from_attributes = True


# ----- Enhanced Feedback Models -----

class FeedbackSubmitRequest(BaseModel):
    feedback_type: str = Field(..., pattern="^(thumbs_up|thumbs_down)$")
    target_type: str = Field(..., pattern="^(artifact|chat_response|assist_response)$")
    target_id: Optional[int] = None
    run_id: Optional[int] = None
    intent: Optional[str] = None  # 'meal_planning', 'routines', 'chores'
    reason: Optional[str] = Field(None, max_length=500)
    reason_tags: Optional[List[str]] = None
    context: Optional[dict] = None  # {prompt_snippet, response_snippet}


class FeedbackSubmitResponse(BaseModel):
    feedback_id: int
    message: str


class FeedbackStatsResponse(BaseModel):
    total_feedback: int
    thumbs_up: int
    thumbs_down: int
    by_intent: dict
    common_issues: List[str]
    common_strengths: List[str]


class ArtifactFeedbackResponse(BaseModel):
    has_feedback: bool
    feedback: Optional[dict] = None


# ----- Legacy Endpoint (keep for backward compatibility) -----

@router.post("", response_model=FeedbackOut)
def submit_feedback_legacy(inp: FeedbackIn, db: Session = Depends(get_db)):
    """Legacy feedback endpoint - kept for backward compatibility."""
    fb = Feedback(
        user_id=inp.user_id,
        run_id=inp.run_id,
        signal=inp.signal,
        comment=inp.comment,
        payload=inp.payload
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


# ----- Enhanced Endpoints -----

@router.post("/submit", response_model=FeedbackSubmitResponse)
async def submit_user_feedback(
    req: FeedbackSubmitRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user),
):
    """
    Submit feedback on AI-generated content.

    Body:
    - feedback_type: "thumbs_up" or "thumbs_down"
    - target_type: "artifact", "chat_response", or "assist_response"
    - target_id: ID of artifact if target_type is "artifact"
    - run_id: ID of the AgentRun (if known)
    - intent: Domain hint ("meal_planning", "routines", "chores")
    - reason: Optional free-text explanation (max 500 chars)
    - reason_tags: Optional list of predefined tags
    - context: Optional dict with prompt_snippet, response_snippet
    """
    feedback_id = store_submit_feedback(
        user_id=user_id,
        feedback_type=req.feedback_type,
        target_type=req.target_type,
        target_id=req.target_id,
        run_id=req.run_id,
        intent=req.intent,
        reason=req.reason,
        reason_tags=req.reason_tags,
        context=req.context,
    )

    analytics.capture(user_id, "feedback_submitted", {
        "signal": req.feedback_type,
        "target_type": req.target_type,
    })

    # Fire-and-forget: process feedback into actionable AI memories
    try:
        process_feedback(
            user_id=user_id,
            signal=req.feedback_type,
            reason_tags=req.reason_tags,
            target_type=req.intent,
            comment=req.reason,
        )
    except Exception:
        pass  # Don't slow down feedback response

    return FeedbackSubmitResponse(
        feedback_id=feedback_id,
        message="Got it — I'll adjust next time."
    )


@router.get("/stats", response_model=FeedbackStatsResponse)
async def get_feedback_stats(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user),
):
    """
    Get aggregated feedback statistics for the current user.
    """
    stats = get_user_feedback_stats(user_id)
    return FeedbackStatsResponse(**stats)


@router.get("/artifact/{artifact_id}", response_model=ArtifactFeedbackResponse)
async def get_artifact_feedback(
    artifact_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user),
):
    """
    Check if feedback has been submitted for a specific artifact.
    """
    feedback = get_feedback_for_artifact(user_id, artifact_id)
    return ArtifactFeedbackResponse(
        has_feedback=feedback is not None,
        feedback=feedback
    )


@router.get("/reason-tags")
async def get_reason_tags(intent: Optional[str] = None):
    """
    Get available reason tags for feedback.

    Query params:
    - intent: Optional domain filter ('meal_planning', 'routines', 'chores').
              Returns domain-specific tags if provided, generic tags otherwise.
    """
    if intent and intent in DOMAIN_REASON_TAGS:
        return DOMAIN_REASON_TAGS[intent]
    return REASON_TAGS

"""
Account management endpoints including account deletion for App Store compliance.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from gateway.db.connection import get_db
from gateway.auth.jwt_handler import get_current_user_id
from gateway.services.account_deletion import delete_user_account
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/account", tags=["account"])


@router.delete("/delete")
async def delete_account(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Permanently delete user account and all associated data.

    This endpoint is required for App Store compliance (Guideline 5.1.1).

    Deletes:
    - User profile and preferences
    - All saved artifacts (meal plans, routines, chores)
    - All memories and personalization data
    - Conversation history
    - Usage history
    - The user account itself

    This action is PERMANENT and cannot be undone.
    """
    try:
        result = delete_user_account(user_id, db)

        return {
            "success": True,
            "message": "Your account and all associated data have been permanently deleted.",
            "details": result["deleted_counts"]
        }

    except Exception as e:
        logger.error(f"Account deletion failed for user {user_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to delete account. Please try again or contact support."
        )


@router.get("/data-summary")
async def get_data_summary(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Get a summary of all data associated with the user's account.
    Useful for showing users what will be deleted.
    """
    counts = {}

    # Count artifacts
    result = db.execute(
        text("SELECT COUNT(*) FROM ai_artifacts WHERE user_id = :uid"),
        {"uid": user_id}
    )
    counts["saved_items"] = result.scalar() or 0

    # Count memories
    result = db.execute(
        text("SELECT COUNT(*) FROM user_memories WHERE user_id = :uid"),
        {"uid": user_id}
    )
    counts["memories"] = result.scalar() or 0

    # Count conversations
    result = db.execute(
        text("SELECT COUNT(*) FROM conversations WHERE user_id = :uid"),
        {"uid": user_id}
    )
    counts["conversations"] = result.scalar() or 0

    # Count agent runs
    result = db.execute(
        text("SELECT COUNT(*) FROM agent_runs WHERE user_id = :uid"),
        {"uid": user_id}
    )
    counts["ai_requests"] = result.scalar() or 0

    return {
        "user_id": user_id,
        "data_counts": counts,
        "message": "This data will be permanently deleted if you delete your account."
    }

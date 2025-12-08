"""
Account deletion service for GDPR/App Store compliance.
"""
from sqlalchemy.orm import Session
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)


def delete_user_account(user_id: int, db: Session) -> dict:
    """
    Permanently delete a user account and all associated data.

    Deletes from tables in order to respect foreign key constraints:
    1. user_memories
    2. ai_artifacts
    3. conversations
    4. routine_runs
    5. grocery_sessions
    6. agent_runs
    7. feedback
    8. user_profiles
    9. households
    10. push_tokens
    11. users

    Returns:
        dict with deletion status and counts
    """
    deleted_counts = {}

    try:
        # 1. Delete user memories
        result = db.execute(
            text("DELETE FROM user_memories WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["memories"] = result.rowcount

        # 2. Delete AI artifacts
        result = db.execute(
            text("DELETE FROM ai_artifacts WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["artifacts"] = result.rowcount

        # 3. Delete conversations
        result = db.execute(
            text("DELETE FROM conversations WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["conversations"] = result.rowcount

        # 4. Delete routine runs
        result = db.execute(
            text("DELETE FROM routine_runs WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["routine_runs"] = result.rowcount

        # 5. Delete grocery sessions
        result = db.execute(
            text("DELETE FROM grocery_sessions WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["grocery_sessions"] = result.rowcount

        # 6. Delete agent runs
        result = db.execute(
            text("DELETE FROM agent_runs WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["agent_runs"] = result.rowcount

        # 7. Delete feedback
        result = db.execute(
            text("DELETE FROM feedback WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["feedback"] = result.rowcount

        # 8. Delete user profile
        result = db.execute(
            text("DELETE FROM user_profiles WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["profile"] = result.rowcount

        # 9. Delete households
        result = db.execute(
            text("DELETE FROM households WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["households"] = result.rowcount

        # 10. Delete push tokens
        result = db.execute(
            text("DELETE FROM push_tokens WHERE user_id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["push_tokens"] = result.rowcount

        # 11. Finally delete the user
        result = db.execute(
            text("DELETE FROM users WHERE id = :uid"),
            {"uid": user_id}
        )
        deleted_counts["user"] = result.rowcount

        db.commit()

        logger.info(f"Successfully deleted account for user {user_id}: {deleted_counts}")

        return {
            "success": True,
            "user_id": user_id,
            "deleted_counts": deleted_counts
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete account for user {user_id}: {e}")
        raise

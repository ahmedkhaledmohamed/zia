"""
Account deletion service for GDPR/App Store compliance.
"""
from sqlalchemy.orm import Session
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)


def table_exists(db: Session, table: str) -> bool:
    """Check if a table exists in the database."""
    result = db.execute(
        text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_name = :table_name
            )
        """),
        {"table_name": table}
    )
    return result.scalar()


def safe_delete(db: Session, table: str, user_id: int, id_column: str = "user_id") -> int:
    """Delete from table if it exists, returning 0 if table doesn't exist."""
    if not table_exists(db, table):
        logger.warning(f"Table {table} does not exist, skipping")
        return 0

    result = db.execute(
        text(f"DELETE FROM {table} WHERE {id_column} = :uid"),
        {"uid": user_id}
    )
    return result.rowcount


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
        # Delete from tables in order (respecting foreign keys)
        deleted_counts["memories"] = safe_delete(db, "user_memories", user_id)
        deleted_counts["artifacts"] = safe_delete(db, "ai_artifacts", user_id)
        deleted_counts["conversations"] = safe_delete(db, "conversations", user_id)
        deleted_counts["routine_runs"] = safe_delete(db, "routine_runs", user_id)
        deleted_counts["grocery_sessions"] = safe_delete(db, "grocery_sessions", user_id)
        deleted_counts["agent_runs"] = safe_delete(db, "agent_runs", user_id)
        deleted_counts["feedback"] = safe_delete(db, "feedback", user_id)
        deleted_counts["profile"] = safe_delete(db, "user_profiles", user_id)
        deleted_counts["households"] = safe_delete(db, "households", user_id)
        deleted_counts["push_tokens"] = safe_delete(db, "push_tokens", user_id)

        # Finally delete the user (different column name: id instead of user_id)
        deleted_counts["user"] = safe_delete(db, "users", user_id, id_column="id")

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

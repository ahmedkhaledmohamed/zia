"""Feedback storage layer.

Provides CRUD operations for user feedback on AI-generated content.
Also writes feedback signals to user memories for personalization.
"""
import json
from collections import Counter
from typing import Dict, Any, List, Optional

from gateway.db.connection import get_connection
from gateway.store.profile import upsert_memory


# Predefined reason tags for quick selection
REASON_TAGS = {
    "positive": [
        "exactly_what_i_needed",
        "great_variety",
        "perfect_for_my_family",
        "saved_me_time",
        "creative_ideas",
        "age_appropriate",
    ],
    "negative": [
        "not_relevant",
        "too_long",
        "too_short",
        "ignored_preferences",
        "ignored_allergies",
        "too_complicated",
        "too_simple",
        "already_suggested",
        "not_age_appropriate",
    ],
}


def submit_feedback(
    user_id: int,
    feedback_type: str,  # 'thumbs_up' or 'thumbs_down'
    target_type: str,    # 'artifact', 'chat_response', 'assist_response'
    target_id: Optional[int] = None,
    run_id: Optional[int] = None,
    intent: Optional[str] = None,
    reason: Optional[str] = None,
    reason_tags: Optional[List[str]] = None,
    context: Optional[Dict[str, Any]] = None,
) -> int:
    """
    Submit user feedback on AI-generated content.

    Also writes a memory entry for personalization.

    Args:
        user_id: User ID
        feedback_type: 'thumbs_up' or 'thumbs_down'
        target_type: What was rated ('artifact', 'chat_response', 'assist_response')
        target_id: ID of the rated item (artifact_id if applicable)
        run_id: ID of the AgentRun that generated this content
        intent: The intent/domain ('meal_planning', 'routines', 'chores')
        reason: Optional free-text explanation
        reason_tags: Optional list of predefined reason tags
        context: Additional context (prompt snippet, response snippet)

    Returns:
        ID of the created feedback record
    """
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO user_feedback
                (user_id, feedback_type, target_type, target_id, run_id, intent, reason, reason_tags, context)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                user_id,
                feedback_type,
                target_type,
                target_id,
                run_id,
                intent,
                reason,
                json.dumps(reason_tags) if reason_tags else None,
                json.dumps(context) if context else None,
            )
        )
        row = cur.fetchone()
        feedback_id = row[0] if row else None

    # Write feedback as memory for personalization
    if feedback_id and intent:
        try:
            _write_feedback_memory(user_id, feedback_id, feedback_type, intent, reason_tags, context)
        except Exception as e:
            # Don't fail if memory write fails
            print(f"Failed to write feedback memory: {e}")

    return feedback_id


def _write_feedback_memory(
    user_id: int,
    feedback_id: int,
    feedback_type: str,
    intent: str,
    reason_tags: Optional[List[str]],
    context: Optional[Dict[str, Any]],
) -> None:
    """
    Write feedback as a memory entry for future personalization.

    For negative feedback, extracts specific dislikes.
    For positive feedback, extracts specific likes.
    """
    # Map intent to domain
    domain_map = {
        "meal_planning": "meals",
        "routines": "routines",
        "chores": "chores",
        "generic": "general",
    }
    domain = domain_map.get(intent, "general")

    # Build memory value
    memory_value = {
        "domain": domain,
        "feedback_id": feedback_id,
        "sentiment": "like" if feedback_type == "thumbs_up" else "dislike",
    }

    # Extract specific signals from tags
    if reason_tags:
        if "ignored_allergies" in reason_tags:
            memory_value["critical_issue"] = "allergy_violation"
        if "ignored_preferences" in reason_tags:
            memory_value["issue"] = "preference_ignored"
        if "already_suggested" in reason_tags:
            memory_value["issue"] = "repetitive"
        if "not_age_appropriate" in reason_tags:
            memory_value["issue"] = "age_mismatch"
        if "great_variety" in reason_tags:
            memory_value["strength"] = "variety"
        if "creative_ideas" in reason_tags:
            memory_value["strength"] = "creativity"
        if "too_long" in reason_tags:
            memory_value["preference"] = "concise"
        if "too_complicated" in reason_tags:
            memory_value["preference"] = "simple"

    # Extract context snippets for learning
    if context:
        if context.get("response_snippet"):
            memory_value["response_snippet"] = context["response_snippet"][:200]

    # Write memory with domain prefix
    key = f"{domain}/feedback/{feedback_id}"
    upsert_memory(
        user_id=user_id,
        kind="feedback",
        key=key,
        value=memory_value,
        ttl_days=180  # Keep feedback memories for 6 months
    )


def get_user_feedback_stats(user_id: int) -> Dict[str, Any]:
    """
    Get aggregated feedback statistics for a user.

    Returns:
        {
            "total_feedback": int,
            "thumbs_up": int,
            "thumbs_down": int,
            "by_intent": {
                "meal_planning": {"up": int, "down": int},
                ...
            },
            "common_issues": ["tag1", "tag2"],
            "common_strengths": ["tag1", "tag2"],
        }
    """
    with get_connection() as _conn, _conn.cursor() as cur:
        # Total counts
        cur.execute(
            """
            SELECT
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE feedback_type = 'thumbs_up') as up,
                COUNT(*) FILTER (WHERE feedback_type = 'thumbs_down') as down
            FROM user_feedback
            WHERE user_id = %s
            """,
            (user_id,)
        )
        row = cur.fetchone()
        total, up, down = row if row else (0, 0, 0)

        # By intent
        cur.execute(
            """
            SELECT
                intent,
                COUNT(*) FILTER (WHERE feedback_type = 'thumbs_up') as up,
                COUNT(*) FILTER (WHERE feedback_type = 'thumbs_down') as down
            FROM user_feedback
            WHERE user_id = %s AND intent IS NOT NULL
            GROUP BY intent
            """,
            (user_id,)
        )
        by_intent = {row[0]: {"up": row[1], "down": row[2]} for row in cur.fetchall()}

        # Common tags in negative feedback
        cur.execute(
            """
            SELECT reason_tags
            FROM user_feedback
            WHERE user_id = %s AND feedback_type = 'thumbs_down' AND reason_tags IS NOT NULL
            ORDER BY created_at DESC
            LIMIT 50
            """,
            (user_id,)
        )
        negative_tags = []
        for row in cur.fetchall():
            tags = row[0] if isinstance(row[0], list) else json.loads(row[0]) if row[0] else []
            negative_tags.extend(tags)

        # Count tag frequencies
        common_issues = [tag for tag, _ in Counter(negative_tags).most_common(5)]

        # Common tags in positive feedback
        cur.execute(
            """
            SELECT reason_tags
            FROM user_feedback
            WHERE user_id = %s AND feedback_type = 'thumbs_up' AND reason_tags IS NOT NULL
            ORDER BY created_at DESC
            LIMIT 50
            """,
            (user_id,)
        )
        positive_tags = []
        for row in cur.fetchall():
            tags = row[0] if isinstance(row[0], list) else json.loads(row[0]) if row[0] else []
            positive_tags.extend(tags)
        common_strengths = [tag for tag, _ in Counter(positive_tags).most_common(5)]

    return {
        "total_feedback": total,
        "thumbs_up": up,
        "thumbs_down": down,
        "by_intent": by_intent,
        "common_issues": common_issues,
        "common_strengths": common_strengths,
    }


def get_feedback_for_artifact(user_id: int, artifact_id: int) -> Optional[Dict[str, Any]]:
    """Check if user has already provided feedback for an artifact."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, feedback_type, reason, reason_tags, created_at
            FROM user_feedback
            WHERE user_id = %s AND target_type = 'artifact' AND target_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (user_id, artifact_id)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "feedback_type": row[1],
        "reason": row[2],
        "reason_tags": row[3] if isinstance(row[3], list) else json.loads(row[3]) if row[3] else [],
        "created_at": row[4].isoformat() if row[4] else None,
    }

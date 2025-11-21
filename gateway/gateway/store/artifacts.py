"""AI artifact storage layer.

Provides CRUD operations for saving and retrieving AI-generated artifacts
such as meal plans and bedtime routines.
"""
import psycopg
import json
from typing import List, Dict, Any, Optional
from gateway.store.profile import conn


def create_artifact(
    user_id: int,
    artifact_type: str,
    title: str,
    payload: Dict[str, Any]
) -> int:
    """Create a new AI artifact for the user.

    Args:
        user_id: ID of the user who owns this artifact
        artifact_type: Type of artifact (e.g., "meal_plan", "bedtime_routine")
        title: Human-readable title for the artifact
        payload: JSON-serializable dictionary containing the artifact data

    Returns:
        The ID of the created artifact
    """
    with conn().cursor() as cur:
        cur.execute(
            """
            INSERT INTO ai_artifacts (user_id, artifact_type, title, payload)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (user_id, artifact_type, title, json.dumps(payload))
        )
        row = cur.fetchone()
        return row[0] if row else None


def list_artifacts(
    user_id: int,
    artifact_type: Optional[str] = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """List AI artifacts for a user.

    Args:
        user_id: ID of the user
        artifact_type: Optional filter by artifact type
        limit: Maximum number of artifacts to return (default 50)

    Returns:
        List of artifact dictionaries with id, user_id, artifact_type, title, payload, created_at
    """
    with conn().cursor() as cur:
        if artifact_type:
            cur.execute(
                """
                SELECT id, user_id, artifact_type, title, payload, created_at
                FROM ai_artifacts
                WHERE user_id=%s AND artifact_type=%s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (user_id, artifact_type, limit)
            )
        else:
            cur.execute(
                """
                SELECT id, user_id, artifact_type, title, payload, created_at
                FROM ai_artifacts
                WHERE user_id=%s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (user_id, limit)
            )

        rows = cur.fetchall()

    artifacts = []
    for row in rows:
        artifacts.append({
            "id": row[0],
            "user_id": row[1],
            "artifact_type": row[2],
            "title": row[3],
            "payload": row[4] if isinstance(row[4], dict) else json.loads(row[4]) if row[4] else {},
            "created_at": row[5].isoformat() if row[5] else None,
        })

    return artifacts


def get_artifact(artifact_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    """Get a specific artifact by ID.

    Args:
        artifact_id: ID of the artifact
        user_id: ID of the user (for authorization check)

    Returns:
        Artifact dictionary or None if not found or unauthorized
    """
    with conn().cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, artifact_type, title, payload, created_at
            FROM ai_artifacts
            WHERE id=%s AND user_id=%s
            """,
            (artifact_id, user_id)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "user_id": row[1],
        "artifact_type": row[2],
        "title": row[3],
        "payload": row[4] if isinstance(row[4], dict) else json.loads(row[4]) if row[4] else {},
        "created_at": row[5].isoformat() if row[5] else None,
    }


def delete_artifact(artifact_id: int, user_id: int) -> bool:
    """Delete a specific artifact by ID for a given user.

    Hard-deletes the row. If we later want "undo" or audit,
    we can add a deleted_at column and switch to soft delete.

    Args:
        artifact_id: ID of the artifact to delete
        user_id: ID of the user (for authorization check)

    Returns:
        True if the artifact was deleted, False if not found or unauthorized
    """
    with conn().cursor() as cur:
        cur.execute(
            """
            DELETE FROM ai_artifacts
            WHERE id=%s AND user_id=%s
            """,
            (artifact_id, user_id),
        )
        return cur.rowcount > 0

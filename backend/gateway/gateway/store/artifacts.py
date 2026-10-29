"""AI artifact storage layer.

Provides CRUD operations for saving and retrieving AI-generated artifacts
such as meal plans and bedtime routines.

Step 31: Writes back lightweight memories when artifacts are saved.
"""
import json
from typing import Any, Dict, List, Optional
from uuid import UUID

from gateway.db.connection import get_connection
from gateway.store.household_members import get_household_user_ids
from gateway.store.profile import upsert_memory


class ArtifactRequestConflict(ValueError):
    """An operation key was reused for different content."""


def create_artifact(
    user_id: int,
    artifact_type: str,
    title: str,
    payload: Dict[str, Any],
    request_id: str | None = None,
) -> int:
    """Create a new AI artifact for the user.

    Step 31: Also writes a lightweight memory for this artifact.

    Args:
        user_id: ID of the user who owns this artifact
        artifact_type: Type of artifact (e.g., "meal_plan", "bedtime_routine")
        title: Human-readable title for the artifact
        payload: JSON-serializable dictionary containing the artifact data

    Returns:
        The ID of the created artifact
    """
    clean_payload = {key: value for key, value in payload.items() if key != "_save_request_id" and not key.startswith("_zia_")}
    stored_payload = dict(clean_payload)
    if request_id is not None:
        request_id = str(UUID(str(request_id)))
        stored_payload["_save_request_id"] = request_id

    with get_connection() as _conn, _conn.transaction(), _conn.cursor() as cur:
        if request_id is not None:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                        (f"zia:artifact:{user_id}:{request_id}",))
            cur.execute("""SELECT id, artifact_type, title, payload FROM ai_artifacts
                           WHERE user_id=%s AND payload->>'_save_request_id'=%s""",
                        (user_id, request_id))
            existing = cur.fetchone()
            if existing:
                previous = existing[3] if isinstance(existing[3], dict) else json.loads(existing[3])
                previous = {key: value for key, value in previous.items() if key != "_save_request_id" and not key.startswith("_zia_")}
                if existing[1:3] != (artifact_type, title) or previous != clean_payload:
                    raise ArtifactRequestConflict("This save was already used for a different plan. Start a new save.")
                return existing[0]
        cur.execute(
            """INSERT INTO ai_artifacts (user_id, artifact_type, title, payload)
               VALUES (%s, %s, %s, %s) RETURNING id""",
            (user_id, artifact_type, title, json.dumps(stored_payload)),
        )
        row = cur.fetchone()
        artifact_id = row[0] if row else None

    # Step 31: Write back memory when artifact is saved (best-effort)
    if artifact_id:
        try:
            _write_artifact_memory(user_id, artifact_id, artifact_type, title, payload)
        except Exception:
            # Don't fail artifact creation if memory write fails
            pass

    return artifact_id


def list_artifacts(
    user_id: int,
    artifact_type: Optional[str] = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """List AI artifacts for a user and their household members.

    M3.2: Queries by household — all members see shared artifacts.

    Args:
        user_id: ID of the user
        artifact_type: Optional filter by artifact type
        limit: Maximum number of artifacts to return (default 50)

    Returns:
        List of artifact dictionaries with id, user_id, artifact_type, title, payload, created_at
    """
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        if artifact_type:
            cur.execute(
                """
                SELECT id, user_id, artifact_type, title, payload, created_at
                FROM ai_artifacts
                WHERE user_id = ANY(%s) AND artifact_type=%s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (household_ids, artifact_type, limit)
            )
        else:
            cur.execute(
                """
                SELECT id, user_id, artifact_type, title, payload, created_at
                FROM ai_artifacts
                WHERE user_id = ANY(%s)
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (household_ids, limit)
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

    M3.2: Allows household members to view each other's artifacts.

    Args:
        artifact_id: ID of the artifact
        user_id: ID of the user (for authorization check)

    Returns:
        Artifact dictionary or None if not found or unauthorized
    """
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, artifact_type, title, payload, created_at
            FROM ai_artifacts
            WHERE id=%s AND user_id = ANY(%s)
            """,
            (artifact_id, household_ids)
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
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM ai_artifacts
            WHERE id=%s AND user_id=%s AND NOT (COALESCE(payload,'{}'::jsonb) ? '_zia_week')
            """,
            (artifact_id, user_id),
        )
        return cur.rowcount > 0


def _write_artifact_memory(
    user_id: int,
    artifact_id: int,
    artifact_type: str,
    title: str,
    payload: Dict[str, Any]
) -> None:
    """
    Write a lightweight memory when an artifact is saved.

    Step 31: Store metadata about the artifact for future personalization.

    Args:
        user_id: User ID
        artifact_id: ID of the created artifact
        artifact_type: Type of artifact (meal_plan, bedtime_routine)
        title: Title of the artifact
        payload: Full artifact payload
    """
    # Determine domain and build memory value based on artifact type
    if artifact_type == "meal_plan":
        # Extract useful metadata from meal plan
        memory_value = {
            "domain": "meals",
            "artifact_id": artifact_id,
            "title": title,
        }

        # Try to extract kids ages if available in payload
        if "kids_ages" in payload:
            memory_value["kids_ages"] = payload["kids_ages"]

        # Try to extract allergies/diet info if available
        if "allergies" in payload:
            memory_value["allergies"] = payload["allergies"]

        # Store with meals/ prefix
        key = f"meals/plan/{artifact_id}"

    elif artifact_type == "bedtime_routine":
        # Extract useful metadata from bedtime routine
        memory_value = {
            "domain": "routines",
            "artifact_id": artifact_id,
            "title": title,
        }

        # Try to extract routine metadata if available
        if "routine_type" in payload:
            memory_value["routine_type"] = payload["routine_type"]

        if "bedtime" in payload:
            memory_value["bedtime"] = payload["bedtime"]

        # Store with routines/ prefix
        key = f"routines/plan/{artifact_id}"

    elif artifact_type == "chore_schedule":
        # Extract useful metadata from chore schedule
        memory_value = {
            "domain": "chores",
            "artifact_id": artifact_id,
            "title": title,
        }

        # Store with chores/ prefix
        key = f"chores/plan/{artifact_id}"

    else:
        # Unknown artifact type - skip memory write
        return

    # Write memory (preference kind for saved artifacts)
    upsert_memory(
        user_id=user_id,
        kind="preference",
        key=key,
        value=memory_value,
        ttl_days=90  # Keep for 90 days
    )

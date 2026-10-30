"""Immutable dated-week artifacts with household-scoped optimistic revisions."""

import hashlib
import json
from datetime import date, timedelta
from uuid import uuid4

from gateway.db.connection import get_connection
from gateway.services.meal_weeks import public_week, shopping_changes
from gateway.store.household_members import get_household_user_ids


class WeekConflict(ValueError):
    def __init__(self, message, current_artifact_id=None):
        super().__init__(message)
        self.current_artifact_id = current_artifact_id


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _artifact(row):
    if not row:
        return None
    return {"id": row[0], "user_id": row[1], "artifact_type": row[2], "title": row[3],
            "payload": row[4] if isinstance(row[4], dict) else json.loads(row[4]),
            "created_at": row[5].isoformat()}


def read_artifact(cur, artifact_id, household_ids):
    cur.execute("""SELECT id,user_id,artifact_type,title,payload,created_at FROM ai_artifacts
                   WHERE id=%s AND user_id=ANY(%s) FOR SHARE""", (artifact_id, household_ids))
    artifact = _artifact(cur.fetchone())
    if not artifact or artifact["artifact_type"] != "meal_plan":
        raise LookupError("Saved meal plan not found or access denied.")
    return artifact


def _latest(cur, starts_on, household_ids):
    cur.execute("""SELECT id,user_id,artifact_type,title,payload,created_at FROM ai_artifacts
                   WHERE user_id=ANY(%s) AND artifact_type='meal_plan'
                   AND payload->'_zia_week'->>'starts_on'=%s
                   ORDER BY id DESC LIMIT 1""", (household_ids, starts_on.isoformat()))
    return _artifact(cur.fetchone())


def get_week(user_id: int, starts_on: date):
    ids = get_household_user_ids(user_id)
    with get_connection() as conn, conn.cursor() as cur:
        artifact = _latest(cur, starts_on, ids)
    return public_week(artifact) if artifact else None


def get_active_week(user_id: int, local_today: date):
    """Choose the latest starting seven-day period that covers this local date.

    A future plan cannot replace today's plan merely because it was saved later.
    Explicit date lookup still opens older and upcoming periods.
    """
    ids = get_household_user_ids(user_id)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id,user_id,artifact_type,title,payload,created_at FROM ai_artifacts
                       WHERE user_id=ANY(%s) AND artifact_type='meal_plan'
                       AND payload->'_zia_week'->>'starts_on'<=%s
                       AND payload->'_zia_week'->>'starts_on'>%s
                       ORDER BY payload->'_zia_week'->>'starts_on' DESC,id DESC LIMIT 1""",
                    (ids, local_today.isoformat(), (local_today - timedelta(days=7)).isoformat()))
        artifact = _artifact(cur.fetchone())
    return public_week(artifact) if artifact else None


def revise_week(user_id, starts_on, timezone, expected_artifact_id, request_data,
                build_payload, request_id=None, preview_hash=None):
    """Preview or save under the same head lock. A retry returns its original receipt.

    The builder only reads authorized saved content and deterministic recipe data.
    It is deliberately not a provider/tool-calling extension point.
    """
    household_ids = sorted(set(get_household_user_ids(user_id)) | {user_id})
    request_hash = digest(request_data)
    with get_connection() as conn, conn.transaction(), conn.cursor() as cur:
        if request_id is not None:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                        (f"zia:week-request:{user_id}:{request_id}",))
            cur.execute("""SELECT id,user_id,artifact_type,title,payload,created_at FROM ai_artifacts
                           WHERE user_id=%s AND payload->'_zia_week'->>'request_id'=%s""",
                        (user_id, str(request_id)))
            receipt = _artifact(cur.fetchone())
            if receipt:
                if receipt["payload"]["_zia_week"]["request_hash"] != request_hash:
                    raise WeekConflict("This request was used for a different dinner change.", receipt["id"])
                return public_week(receipt)
        # Serialize overlapping households in a stable order, as grocery starts do.
        for member_id in household_ids:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                        (f"zia:meal-week:{member_id}:{starts_on.isoformat()}",))
        current = _latest(cur, starts_on, household_ids)
        current_id = current["id"] if current else None
        if current_id != expected_artifact_id:
            raise WeekConflict("The saved week changed. Reload it before applying this dinner change.", current_id)
        previous = current["payload"]["_zia_week"] if current else None
        if previous and previous["timezone"] != timezone:
            raise WeekConflict("This week uses another household timezone. Review the saved week first.", current_id)
        payload = build_payload(cur, household_ids, current)
        # Metadata is server-owned; callers can only supply meal content here.
        if any(key.startswith("_zia_") for key in payload):
            raise ValueError("Week metadata cannot be supplied as meal content.")
        preview = {"starts_on": starts_on.isoformat(), "timezone": timezone,
                   "expected_artifact_id": current_id, "payload": payload,
                   "shopping_changes": shopping_changes(current["payload"] if current else None, payload),
                   "shopping_policy": "preserve_existing_trips"}
        calculated_hash = digest(preview)
        if request_id is None:
            return {**preview, "preview_hash": calculated_hash}
        if calculated_hash != preview_hash:
            raise WeekConflict("The dinner or shopping preview changed. Review it again before saving.", current_id)
        revision = previous["revision"] + 1 if previous else 1
        payload["_zia_week"] = {"schema_version": 1,
                                "week_id": previous["week_id"] if previous else str(uuid4()),
                                "revision": revision, "starts_on": starts_on.isoformat(), "timezone": timezone,
                                "previous_artifact_id": current_id,
                                "source_artifact_id": request_data.get("source_artifact_id", previous.get("source_artifact_id") if previous else None),
                                "request_id": str(request_id), "request_hash": request_hash,
                                "shopping_changes": preview["shopping_changes"]}
        cur.execute("""INSERT INTO ai_artifacts(user_id,artifact_type,title,payload)
                       VALUES(%s,'meal_plan',%s,%s)
                       RETURNING id,user_id,artifact_type,title,payload,created_at""",
                    (user_id, f"Meal week of {starts_on.isoformat()}, version {revision}", json.dumps(payload)))
        return public_week(_artifact(cur.fetchone()))

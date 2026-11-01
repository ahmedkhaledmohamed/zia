"""User profile and memory storage layer.

Provides CRUD operations for user profiles and long-term memories.
Uses raw psycopg connections for direct database access.

Pantry structure:
{
    "items": [
        {"name": "pasta", "quantity": 2, "unit": "boxes"},
        {"name": "kid yogurt", "quantity": 4, "unit": "cups"},
        {"name": "olive oil", "quantity": 1, "unit": "bottle"}
    ],
    "last_updated": "2025-11-27T10:15:00Z"
}
"""
import datetime as dt
import hashlib
import json
import os
from typing import Any, Dict, List, Optional

from gateway.crypto.field_enc import maybe_decrypt, maybe_encrypt
from gateway.db.connection import get_connection
from gateway.services.profile_review import merge_context, snapshot

TTL_DAYS = int(os.getenv("MEMORY_TTL_DAYS", "90"))
RETRACTION_KIND = "memory_retraction"


def _retraction_key(user_id: int, key: str) -> str:
    # Do not retain the original, potentially human-readable fact key.
    digest = hashlib.sha256(f"{user_id}\0{key}".encode()).hexdigest()
    return "retracted/" + digest


# -------- Profiles --------

def get_or_create_profile(user_id: int) -> Dict[str, Any]:
    """Get user profile, creating if it doesn't exist."""
    with get_connection() as _conn, _conn.cursor() as cur:
        # Touch to ensure profile exists
        cur.execute("SELECT touch_user_profile(%s)", (user_id,))

        # Fetch profile
        cur.execute("""
            SELECT user_id, consent_ai, consent_analytics, household, pantry, schedule, preferences
            FROM user_profiles WHERE user_id=%s
        """, (user_id,))
        row = cur.fetchone()

    if not row:
        # Should not happen after touch, but handle gracefully
        return snapshot({
            "user_id": user_id,
            "consent_ai": True,
            "consent_analytics": True,
            "household": {"adults": [{"name": "Me", "role": "parent"}], "kids": []},
            "pantry": {"items": [], "last_updated": None},
            "schedule": {},
            "preferences": _ensure_onboarding_defaults({}),
        })

    return snapshot(_profile_row(row))


def _profile_row(row):
    return {
        "user_id": row[0], "consent_ai": row[1], "consent_analytics": row[2],
        "household": row[3] or {}, "pantry": row[4] or {}, "schedule": row[5] or {},
        "preferences": _ensure_onboarding_defaults(row[6] or {}),
    }


def _ensure_onboarding_defaults(preferences: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure onboarding-related fields have sensible defaults."""
    if "onboarding_completed" not in preferences:
        preferences["onboarding_completed"] = False
    if "onboarding_version" not in preferences:
        preferences["onboarding_version"] = 0
    # beta_cohort is optional - only present if explicitly set
    return preferences


def update_profile(user_id: int, patch: Dict[str, Any], *, expected_revision=None,
                   request_id=None, reviewed=()) -> Dict[str, Any]:
    """Merge against the locked current row; optionally reject stale context edits."""
    allowed = {"consent_ai", "consent_analytics", "household", "pantry", "schedule", "preferences"}
    patch = {key: value for key, value in patch.items() if key in allowed}
    with get_connection() as _conn, _conn.transaction(), _conn.cursor() as cur:
        cur.execute("SELECT touch_user_profile(%s)", (user_id,))
        cur.execute("""
            SELECT user_id, consent_ai, consent_analytics, household, pantry, schedule, preferences
            FROM user_profiles WHERE user_id=%s FOR UPDATE
        """, (user_id,))
        row = cur.fetchone()
        if row is None:
            raise LookupError("Household profile was not found.")
        current = _profile_row(row)
        updated, receipt, write = merge_context(current, patch, reviewed, request_id, expected_revision)
        if write:
            keys = set(patch)
            if updated["preferences"] != current["preferences"]:
                keys.add("preferences")
            if keys:
                ordered = sorted(keys)
                values = [json.dumps(updated[key]) if key not in ("consent_ai", "consent_analytics")
                          else updated[key] for key in ordered]
                cur.execute("UPDATE user_profiles SET " + ", ".join(key + "=%s" for key in ordered)
                            + ", updated_at=NOW() WHERE user_id=%s", (*values, user_id))
        return snapshot(updated, receipt)


# -------- Memories --------

def ai_memory_allowed(user_id: int) -> bool:
    """Check the current persisted opt-in without creating or loading a profile."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT consent_ai FROM user_profiles WHERE user_id=%s", (user_id,))
        row = cur.fetchone()
    return row is not None and row[0] is True


def upsert_memory(
    user_id: int,
    kind: str,
    key: Optional[str],
    value: Dict[str, Any],
    ttl_days: Optional[int] = None,
    *, require_ai_consent: bool = False,
    observed_at: dt.datetime | None = None,
) -> int | None:
    """Insert or update a memory.

    If key is provided, upserts based on (user_id, key).
    Otherwise, always inserts a new row.
    Automatic AI writes lock and recheck consent in the write transaction.
    """
    if observed_at is not None and (observed_at.tzinfo is None or observed_at.utcoffset() is None):
        raise ValueError("Memory observation time must include a timezone")
    ttl = ttl_days if ttl_days is not None else TTL_DAYS
    exp = (dt.datetime.utcnow() + dt.timedelta(days=ttl)) if ttl > 0 else None

    # Encrypt value if FIELD_ENC_KEY is set, otherwise use JSONB directly
    import os
    if os.getenv("FIELD_ENC_KEY"):
        payload = json.dumps(value).encode("utf-8")
        enc = maybe_encrypt(payload)
    else:
        # No encryption - store as JSONB
        enc = json.dumps(value)

    with get_connection() as _conn, _conn.transaction(), _conn.cursor() as cur:
        if require_ai_consent:
            cur.execute("SELECT consent_ai FROM user_profiles WHERE user_id=%s FOR SHARE", (user_id,))
            consent = cur.fetchone()
            if consent is None or consent[0] is not True:
                return None
            if key:
                cur.execute("""
                    SELECT created_at FROM user_memories
                    WHERE user_id=%s AND key=%s AND kind=%s
                """, (user_id, _retraction_key(user_id, key), RETRACTION_KIND))
                retraction = cur.fetchone()
                if retraction is not None and (observed_at is None or observed_at <= retraction[0]):
                    return None
        if key:
            # Upsert by key
            cur.execute("""
                INSERT INTO user_memories (user_id, kind, key, value, expires_at, created_at)
                VALUES (%s, %s, %s, %s, %s, COALESCE(%s::timestamptz, NOW()))
                ON CONFLICT (user_id, key) DO UPDATE
                  SET value=EXCLUDED.value,
                      kind=EXCLUDED.kind,
                      expires_at=EXCLUDED.expires_at,
                      created_at=EXCLUDED.created_at
                WHERE %s::timestamptz IS NULL OR user_memories.created_at <= EXCLUDED.created_at
                RETURNING id
            """, (user_id, kind, key, enc, exp, observed_at, observed_at))
        else:
            # Always insert new (no key means no deduplication)
            cur.execute("""
                INSERT INTO user_memories (user_id, kind, key, value, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """, (user_id, kind, None, enc, exp))

        row = cur.fetchone()
        return int(row[0]) if row is not None else None


def query_memories(
    user_id: int,
    kinds: Optional[List[str]] = None,
    key_prefix: Optional[str] = None,
    include_expired: bool = False,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Query user memories with optional filters."""
    # Retraction markers are internal metadata, never user facts or context.
    conds = ["user_id=%s", "kind <> %s"]
    vals = [user_id, RETRACTION_KIND]

    if kinds:
        conds.append("kind = ANY(%s)")
        vals.append(kinds)

    if key_prefix:
        conds.append("key LIKE %s")
        vals.append(key_prefix + "%")

    if not include_expired:
        conds.append("(expires_at IS NULL OR expires_at > NOW())")

    where = " AND ".join(conds)
    q = f"""
        SELECT id, kind, key, value, created_at, expires_at
        FROM user_memories
        WHERE {where}
        ORDER BY created_at DESC, id DESC
        LIMIT %s
    """
    vals.append(limit)

    out = []
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(q, tuple(vals))
        for (mid, kind, key, value, created_at, expires_at) in cur.fetchall():
            # Decrypt value
            if isinstance(value, memoryview):
                raw = value.tobytes()
            elif isinstance(value, (bytes, bytearray)):
                raw = bytes(value)
            else:
                # Handle JSONB that's already decoded
                try:
                    obj = value if isinstance(value, dict) else json.loads(value)
                    out.append({
                        "id": mid,
                        "kind": kind,
                        "key": key,
                        "value": obj,
                        "created_at": str(created_at),
                        "expires_at": str(expires_at) if expires_at else None,
                    })
                    continue
                except Exception:
                    raw = str(value).encode("utf-8")

            try:
                obj = json.loads(maybe_decrypt(raw).decode("utf-8"))
            except Exception:
                obj = {"text": "<unreadable>"}

            out.append({
                "id": mid,
                "kind": kind,
                "key": key,
                "value": obj,
                "created_at": str(created_at),
                "expires_at": str(expires_at) if expires_at else None,
            })

    return out


def retracted_memory_cutoffs(user_id: int, keys: list[str]) -> dict[str, dt.datetime]:
    """Return observation cutoffs for candidate keys, never source fact content."""
    candidates = {_retraction_key(user_id, key): key for key in keys}
    if not candidates:
        return {}
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT key, value, created_at FROM user_memories
            WHERE user_id=%s AND kind=%s AND key=ANY(%s)""",
                    (user_id, RETRACTION_KIND, list(candidates)))
        result = {}
        for key, value, deleted_at in cur.fetchall():
            try:
                metadata = value if isinstance(value, dict) else json.loads(value)
                cutoff = dt.datetime.fromisoformat(metadata["forgotten_observed_at"])
                if cutoff.tzinfo is None:
                    raise ValueError("Retraction observation lacks timezone")
            except (KeyError, ValueError, TypeError):
                # Old markers lack the deleted observation time. Preserve their
                # conservative boundary; do not rewrite existing personal data.
                cutoff = deleted_at
            result[candidates[key]] = cutoff
        return result


def delete_memory(user_id: int, mem_id: int) -> bool:
    """Remove an owned memory; block stale automatic recreation of its exact KG key.

    The profile lock serializes with consent-guarded extraction writes. A writer
    finishing first is deleted; one finishing later checks its request time against the retraction marker.
    The marker retains no original key, value or evidence. Semantically equivalent
    facts with different keys still require the separate correction policy.
    """
    with get_connection() as _conn, _conn.transaction(), _conn.cursor() as cur:
        cur.execute("SELECT user_id FROM user_profiles WHERE user_id=%s FOR UPDATE", (user_id,))
        cur.execute(
            "DELETE FROM user_memories WHERE id=%s AND user_id=%s RETURNING kind, key, created_at",
            (mem_id, user_id),
        )
        row = cur.fetchone()
        if row is None:
            return False
        kind, key, observed_at = row
        if kind in {"kg_preference", "kg_schedule", "kg_history", "kg_pattern"} and key:
            cur.execute("""
                INSERT INTO user_memories (user_id, kind, key, value, expires_at)
                VALUES (%s, %s, %s, %s, NULL)
                ON CONFLICT (user_id, key) DO UPDATE
                  SET kind=EXCLUDED.kind, value=EXCLUDED.value, expires_at=NULL, created_at=NOW()
            """, (user_id, RETRACTION_KIND, _retraction_key(user_id, key),
                  json.dumps({"source": "user_retraction",
                              "forgotten_observed_at": observed_at.isoformat()})))
        return True

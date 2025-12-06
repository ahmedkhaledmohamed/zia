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
import os
import json
import psycopg
import datetime as dt
from typing import Any, Dict, Optional, List

from gateway.crypto.field_enc import maybe_encrypt, maybe_decrypt

TTL_DAYS = int(os.getenv("MEMORY_TTL_DAYS", "90"))


def conn():
    """Get database connection."""
    dsn = os.getenv("DATABASE_URL")
    # Strip SQLAlchemy-style driver prefix if present
    if dsn and dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")
    return psycopg.connect(dsn, autocommit=True)


# -------- Profiles --------

def get_or_create_profile(user_id: int) -> Dict[str, Any]:
    """Get user profile, creating if it doesn't exist."""
    with conn().cursor() as cur:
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
        return {
            "user_id": user_id,
            "consent_ai": True,
            "consent_analytics": True,
            "household": {"adults": [{"name": "Me", "role": "parent"}], "kids": []},
            "pantry": {"items": [], "last_updated": None},
            "schedule": {},
            "preferences": _ensure_onboarding_defaults({}),
        }

    # Ensure onboarding defaults are present in preferences
    preferences = _ensure_onboarding_defaults(row[6] or {})

    return {
        "user_id": row[0],
        "consent_ai": row[1],
        "consent_analytics": row[2],
        "household": row[3] or {},
        "pantry": row[4] or {},
        "schedule": row[5] or {},
        "preferences": preferences,
    }


def _ensure_onboarding_defaults(preferences: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure onboarding-related fields have sensible defaults."""
    if "onboarding_completed" not in preferences:
        preferences["onboarding_completed"] = False
    if "onboarding_version" not in preferences:
        preferences["onboarding_version"] = 0
    # beta_cohort is optional - only present if explicitly set
    return preferences


def update_profile(user_id: int, patch: Dict[str, Any]) -> Dict[str, Any]:
    """Update user profile with partial data.

    For JSONB fields (household, pantry, schedule, preferences), this performs
    a shallow merge with existing values rather than replacing entirely.
    This preserves fields like onboarding_completed when only updating timezone.
    """
    allowed = {"consent_ai", "consent_analytics", "household", "pantry", "schedule", "preferences"}
    jsonb_fields = {"household", "pantry", "schedule", "preferences"}
    sets = []
    vals = []

    # Get current profile to merge JSONB fields
    current = get_or_create_profile(user_id)

    for k, v in patch.items():
        if k in allowed:
            if k in jsonb_fields and isinstance(v, dict):
                # Merge with existing JSONB field instead of replacing
                existing = current.get(k, {}) or {}
                merged = {**existing, **v}
                sets.append(f"{k}=%s")
                vals.append(json.dumps(merged))
            elif isinstance(v, (dict, list)):
                sets.append(f"{k}=%s")
                vals.append(json.dumps(v))
            else:
                sets.append(f"{k}=%s")
                vals.append(v)

    if not sets:
        # No valid fields to update
        return get_or_create_profile(user_id)

    # Add updated_at
    sets.append("updated_at=NOW()")

    q = f"UPDATE user_profiles SET {', '.join(sets)} WHERE user_id=%s"
    vals.append(user_id)

    with conn().cursor() as cur:
        cur.execute(q, tuple(vals))

    return get_or_create_profile(user_id)


# -------- Memories --------

def upsert_memory(
    user_id: int,
    kind: str,
    key: Optional[str],
    value: Dict[str, Any],
    ttl_days: Optional[int] = None
) -> int:
    """Insert or update a memory.

    If key is provided, upserts based on (user_id, key).
    Otherwise, always inserts a new row.
    """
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

    with conn().cursor() as cur:
        if key:
            # Upsert by key
            cur.execute("""
                INSERT INTO user_memories (user_id, kind, key, value, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, key) DO UPDATE
                  SET value=EXCLUDED.value,
                      kind=EXCLUDED.kind,
                      expires_at=EXCLUDED.expires_at,
                      created_at=NOW()
                RETURNING id
            """, (user_id, kind, key, enc, exp))
        else:
            # Always insert new (no key means no deduplication)
            cur.execute("""
                INSERT INTO user_memories (user_id, kind, key, value, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """, (user_id, kind, None, enc, exp))

        row = cur.fetchone()
        return int(row[0])


def query_memories(
    user_id: int,
    kinds: Optional[List[str]] = None,
    key_prefix: Optional[str] = None,
    include_expired: bool = False,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Query user memories with optional filters."""
    conds = ["user_id=%s"]
    vals = [user_id]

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
        ORDER BY id DESC
        LIMIT %s
    """
    vals.append(limit)

    out = []
    with conn().cursor() as cur:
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


def delete_memory(user_id: int, mem_id: int) -> bool:
    """Delete a memory by ID (only if owned by user_id)."""
    with conn().cursor() as cur:
        cur.execute(
            "DELETE FROM user_memories WHERE id=%s AND user_id=%s",
            (mem_id, user_id)
        )
        return cur.rowcount > 0

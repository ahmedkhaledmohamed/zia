"""Grocery session storage layer.

Tracks shopping trips, item checking, and syncs to pantry.
"""
import json
import math
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from gateway.db.connection import get_connection
from gateway.store.household_members import get_household_user_ids


class ActiveSessionExists(ValueError):
    def __init__(self, session_id: int):
        super().__init__("A shopping trip is already active.")
        self.session_id = session_id


def create_grocery_session(
    user_id: int,
    items: List[Dict[str, Any]],
    artifact_id: Optional[int] = None,
    auto_add_to_pantry: bool = True,
    store_name: Optional[str] = None,
) -> int:
    """
    Create a new grocery shopping session.

    Args:
        user_id: User ID
        items: List of grocery items [{name, aisle, quantity, unit}]
        artifact_id: Optional meal plan artifact this list came from
        auto_add_to_pantry: Whether to auto-add checked items to pantry
        store_name: Optional store name

    Returns:
        Session ID
    """
    # Normalize items with initial state
    normalized_items = []
    for item in items:
        normalized_items.append({
            "name": item.get("name", "Unknown item"),
            "aisle": item.get("aisle", "Other"),
            "quantity": item.get("quantity"),
            "unit": item.get("unit") or "",
            "checked": False,
            "checked_at": None,
            "skipped": False,
        })

    household_ids = sorted(set(get_household_user_ids(user_id)) | {user_id})
    with get_connection() as _conn, _conn.transaction(), _conn.cursor() as cur:
        # Lock overlapping households in the same order, including when membership changes.
        for member_id in household_ids:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                        (f"zia:grocery-start:{member_id}",))
        cur.execute("""SELECT id, artifact_id FROM grocery_sessions
                       WHERE user_id=ANY(%s) AND status='in_progress'
                       ORDER BY started_at DESC LIMIT 1 FOR UPDATE""", (household_ids,))
        active = cur.fetchone()
        if active:
            if artifact_id is not None and active[1] == artifact_id:
                return active[0]
            raise ActiveSessionExists(active[0])
        cur.execute(
            """
            INSERT INTO grocery_sessions
                (user_id, artifact_id, items, items_total, items_checked,
                 auto_add_to_pantry, store_name, status)
            VALUES (%s, %s, %s, %s, 0, %s, %s, 'in_progress')
            RETURNING id
            """,
            (
                user_id,
                artifact_id,
                json.dumps(normalized_items),
                len(normalized_items),
                auto_add_to_pantry,
                store_name,
            )
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_session(session_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    """Get a grocery session by ID (M3.2: household-scoped)."""
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, artifact_id, status, started_at, completed_at,
                   items, items_total, items_checked, auto_add_to_pantry,
                   store_name, notes
            FROM grocery_sessions
            WHERE id = %s AND user_id = ANY(%s)
            """,
            (session_id, household_ids)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "artifact_id": row[1],
        "status": row[2],
        "started_at": row[3].isoformat() if row[3] else None,
        "completed_at": row[4].isoformat() if row[4] else None,
        "items": row[5] if isinstance(row[5], list) else json.loads(row[5]) if row[5] else [],
        "items_total": row[6],
        "items_checked": row[7],
        "auto_add_to_pantry": row[8],
        "store_name": row[9],
        "notes": row[10],
    }


def get_active_session(user_id: int) -> Optional[Dict[str, Any]]:
    """Get the household's currently active grocery session (M3.2: shared)."""
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, artifact_id, status, started_at, items, items_total,
                   items_checked, auto_add_to_pantry, store_name
            FROM grocery_sessions
            WHERE user_id = ANY(%s) AND status = 'in_progress'
            ORDER BY started_at DESC
            LIMIT 1
            """,
            (household_ids,)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "artifact_id": row[1],
        "status": row[2],
        "started_at": row[3].isoformat() if row[3] else None,
        "items": row[4] if isinstance(row[4], list) else json.loads(row[4]) if row[4] else [],
        "items_total": row[5],
        "items_checked": row[6],
        "auto_add_to_pantry": row[7],
        "store_name": row[8],
    }


def _locked_session(cur, session_id: int, household_ids: list[int]):
    cur.execute("""SELECT status, items, items_total, auto_add_to_pantry, items_checked, artifact_id
                   FROM grocery_sessions WHERE id=%s AND user_id=ANY(%s) FOR UPDATE""",
                (session_id, household_ids))
    row = cur.fetchone()
    if not row:
        return None
    return {"id": session_id, "status": row[0],
            "items": row[1] if isinstance(row[1], list) else json.loads(row[1] or "[]"),
            "items_total": row[2], "auto_add_to_pantry": row[3], "items_checked": row[4],
            "artifact_id": row[5]}


def _change_item(session_id: int, user_id: int, item_name: str, unit: str | None, checked: bool | None):
    household_ids = get_household_user_ids(user_id)
    with get_connection() as conn, conn.transaction(), conn.cursor() as cur:
        session = _locked_session(cur, session_id, household_ids)
        if not session:
            return {"error": "Session not found"}
        if session["status"] != "in_progress":
            return {"error": "Session is not in progress"}
        items = session["items"]
        matches = [item for item in items if item["name"].lower() == item_name.lower()
                   and (unit is None or (item.get("unit") or "") == unit)]
        if len(matches) != 1:
            return {"error": "Item not found or ambiguous; specify its unit."}
        matches[0].update(checked=bool(checked), skipped=checked is None,
                          checked_at=datetime.now(timezone.utc).isoformat() if checked else None)
        items_checked = sum(bool(item["checked"]) for item in items)
        cur.execute("""UPDATE grocery_sessions SET items=%s, items_checked=%s
                       WHERE id=%s AND user_id=ANY(%s)""",
                    (json.dumps(items), items_checked, session_id, household_ids))
        if checked is None:
            return {"status": "skipped", "item": item_name}
        return {"session_id": session_id, "items_checked": items_checked,
                "items_total": session["items_total"],
                "progress_percent": round(items_checked / session["items_total"] * 100, 1) if session["items_total"] > 0 else 0}


def check_item(session_id: int, user_id: int, item_name: str, checked: bool = True,
               unit: str | None = None) -> dict[str, Any]:
    return _change_item(session_id, user_id, item_name, unit, checked)


def skip_item(session_id: int, user_id: int, item_name: str,
              unit: str | None = None) -> dict[str, Any]:
    return _change_item(session_id, user_id, item_name, unit, None)


def _merge_pantry(pantry: dict[str, Any], items: list[dict[str, Any]]):
    pantry = deepcopy(pantry)
    pantry_items = pantry.setdefault("items", [])
    if not isinstance(pantry_items, list) or any(not isinstance(item, dict) for item in pantry_items):
        raise ValueError("Review pantry quantities before completing this trip.")
    added = []
    for item in items:
        quantity = item.get("quantity")
        if quantity is None:
            continue
        if type(quantity) not in (int, float) or not math.isfinite(quantity) or quantity <= 0:
            raise ValueError("Review shopping quantities before completing this trip.")
        unit = item.get("unit") or ""
        existing = next((entry for entry in pantry_items
                         if str(entry.get("name", "")).strip().lower() == item["name"].strip().lower()
                         and (entry.get("unit") or "") == unit
                         and type(entry.get("quantity")) in (int, float)), None)
        if existing is None:
            pantry_items.append({"name": item["name"], "quantity": quantity, "unit": unit})
        else:
            if not math.isfinite(existing["quantity"]) or existing["quantity"] < 0:
                raise ValueError("Review pantry quantities before completing this trip.")
            existing["quantity"] += quantity
        added.append(item["name"])
    if added:
        pantry["last_updated"] = datetime.now(timezone.utc).isoformat()
    return pantry, added


def _update_pantry(cur, user_id: int, items: list[dict[str, Any]]) -> list[str]:
    if not any(item.get("quantity") is not None for item in items):
        return []
    cur.execute("SELECT touch_user_profile(%s)", (user_id,))
    cur.execute("SELECT pantry FROM user_profiles WHERE user_id=%s FOR UPDATE", (user_id,))
    row = cur.fetchone()
    if not row:
        raise ValueError("Household pantry is unavailable. Try again.")
    pantry = row[0] if isinstance(row[0], dict) else json.loads(row[0] or "{}")
    pantry, added = _merge_pantry(pantry, items)
    if added:
        cur.execute("UPDATE user_profiles SET pantry=%s, updated_at=NOW() WHERE user_id=%s",
                    (json.dumps(pantry), user_id))
    return added


def _completion_response(session, added):
    return {"session_id": session["id"], "status": "completed",
            "items_checked": sum(bool(item["checked"]) for item in session["items"]),
            "items_skipped": sum(bool(item.get("skipped")) for item in session["items"]),
            "items_total": session["items_total"], "items_added_to_pantry": added}


def complete_session(session_id: int, user_id: int, notes: Optional[str] = None) -> dict[str, Any]:
    household_ids = get_household_user_ids(user_id)
    with get_connection() as conn, conn.transaction(), conn.cursor() as cur:
        session = _locked_session(cur, session_id, household_ids)
        if not session:
            return {"error": "Session not found"}
        checked = [item for item in session["items"] if item["checked"]]
        if session["status"] == "completed":
            added = [item["name"] for item in checked if item.get("quantity") is not None] if session["auto_add_to_pantry"] else []
            return _completion_response(session, added)
        if session["status"] != "in_progress":
            return {"error": "Session is already abandoned"}
        added = _update_pantry(cur, user_id, checked) if session["auto_add_to_pantry"] else []
        cur.execute("""UPDATE grocery_sessions SET status='completed', completed_at=%s, notes=%s
                       WHERE id=%s AND user_id=ANY(%s)""",
                    (datetime.now(timezone.utc), notes, session_id, household_ids))
        return _completion_response(session, added)


def abandon_session(session_id: int, user_id: int) -> dict[str, Any]:
    household_ids = get_household_user_ids(user_id)
    with get_connection() as conn, conn.transaction(), conn.cursor() as cur:
        session = _locked_session(cur, session_id, household_ids)
        if not session:
            return {"error": "Session not found"}
        if session["status"] == "completed":
            return {"error": "Session is already completed"}
        if session["status"] != "abandoned":
            cur.execute("""UPDATE grocery_sessions SET status='abandoned', completed_at=%s
                           WHERE id=%s AND user_id=ANY(%s)""",
                        (datetime.now(timezone.utc), session_id, household_ids))
        return {"session_id": session_id, "status": "abandoned",
                "items_checked": session["items_checked"], "items_total": session["items_total"]}


def get_shopping_stats(user_id: int, days: int = 30) -> Dict[str, Any]:
    """Get shopping statistics for the user."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                COUNT(*) as total_trips,
                COUNT(*) FILTER (WHERE status = 'completed') as completed_trips,
                COALESCE(SUM(items_checked) FILTER (WHERE status = 'completed'), 0) as total_items_bought,
                AVG(items_checked::float / NULLIF(items_total, 0) * 100)
                    FILTER (WHERE status = 'completed') as avg_completion_rate
            FROM grocery_sessions
            WHERE user_id = %s AND started_at >= %s
            """,
            (user_id, cutoff)
        )
        row = cur.fetchone()

    total_trips, completed, items_bought, avg_rate = row if row else (0, 0, 0, None)

    return {
        "total_trips": total_trips or 0,
        "completed_trips": completed or 0,
        "total_items_bought": int(items_bought) if items_bought else 0,
        "avg_completion_rate": round(avg_rate, 1) if avg_rate else None,
        "days_analyzed": days,
    }

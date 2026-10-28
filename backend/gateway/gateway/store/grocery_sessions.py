"""Grocery session storage layer.

Tracks shopping trips, item checking, and syncs to pantry.
"""
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from gateway.db.connection import get_connection
from gateway.store.profile import get_or_create_profile, update_profile
from gateway.store.household_members import get_household_user_ids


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
            "quantity": item.get("quantity", 1),
            "unit": item.get("unit", ""),
            "checked": False,
            "checked_at": None,
            "skipped": False,
        })

    with get_connection() as _conn, _conn.cursor() as cur:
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


def check_item(
    session_id: int,
    user_id: int,
    item_name: str,
    checked: bool = True,
    unit: str | None = None,
) -> Dict[str, Any]:
    """
    Check or uncheck a grocery item.

    Returns updated session info.
    """
    session = get_session(session_id, user_id)
    if not session:
        return {"error": "Session not found"}

    if session["status"] != "in_progress":
        return {"error": "Session is not in progress"}

    items = session["items"]
    matches = [item for item in items if item["name"].lower() == item_name.lower()
               and (unit is None or item.get("unit", "") == unit)]
    if len(matches) != 1:
        return {"error": "Item not found or ambiguous; specify its unit."}

    now = datetime.now(timezone.utc).isoformat()
    items_checked = 0

    # Find and update the item
    item_found = False
    for item in items:
        if item is matches[0]:
            item["checked"] = checked
            item["checked_at"] = now if checked else None
            item["skipped"] = False  # Unmark skipped if checking
            item_found = True

        if item["checked"]:
            items_checked += 1

    if not item_found:
        return {"error": f"Item '{item_name}' not found"}

    # Update database (M3.2: household-scoped)
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE grocery_sessions
            SET items = %s, items_checked = %s
            WHERE id = %s AND user_id = ANY(%s)
            """,
            (json.dumps(items), items_checked, session_id, household_ids)
        )

    return {
        "session_id": session_id,
        "items_checked": items_checked,
        "items_total": session["items_total"],
        "progress_percent": round(items_checked / session["items_total"] * 100, 1) if session["items_total"] > 0 else 0,
    }


def skip_item(
    session_id: int,
    user_id: int,
    item_name: str,
    unit: str | None = None,
) -> Dict[str, Any]:
    """
    Mark an item as skipped (not available / decided not to buy).
    """
    session = get_session(session_id, user_id)
    if not session:
        return {"error": "Session not found"}

    if session["status"] != "in_progress":
        return {"error": "Session is not in progress"}

    items = session["items"]
    matches = [item for item in items if item["name"].lower() == item_name.lower()
               and (unit is None or item.get("unit", "") == unit)]
    if len(matches) != 1:
        return {"error": "Item not found or ambiguous; specify its unit."}

    item_found = False

    for item in items:
        if item is matches[0]:
            item["skipped"] = True
            item["checked"] = False
            item["checked_at"] = None
            item_found = True
            break

    if not item_found:
        return {"error": f"Item '{item_name}' not found"}

    # Recalculate checked count
    items_checked = sum(1 for item in items if item["checked"])

    # M3.2: household-scoped update
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE grocery_sessions
            SET items = %s, items_checked = %s
            WHERE id = %s AND user_id = ANY(%s)
            """,
            (json.dumps(items), items_checked, session_id, household_ids)
        )

    return {"status": "skipped", "item": item_name}


def complete_session(
    session_id: int,
    user_id: int,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Complete a grocery session.

    If auto_add_to_pantry is True, adds checked items to user's pantry.
    """
    session = get_session(session_id, user_id)
    if not session:
        return {"error": "Session not found"}

    if session["status"] != "in_progress":
        return {"error": "Session is already completed or abandoned"}

    items = session["items"]
    checked_items = [item for item in items if item["checked"]]
    skipped_items = [item for item in items if item.get("skipped")]

    # Auto-add to pantry if enabled
    items_added_to_pantry = []
    if session["auto_add_to_pantry"] and checked_items:
        items_added_to_pantry = _add_items_to_pantry(user_id, checked_items)

    # Update session status (M3.2: household-scoped)
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE grocery_sessions
            SET status = 'completed', completed_at = %s, notes = %s
            WHERE id = %s AND user_id = ANY(%s)
            """,
            (datetime.now(timezone.utc), notes, session_id, household_ids)
        )

    return {
        "session_id": session_id,
        "status": "completed",
        "items_checked": len(checked_items),
        "items_skipped": len(skipped_items),
        "items_total": session["items_total"],
        "items_added_to_pantry": items_added_to_pantry,
    }


def abandon_session(session_id: int, user_id: int) -> Dict[str, Any]:
    """Abandon a grocery session without completing (M3.2: household-scoped)."""
    household_ids = get_household_user_ids(user_id)
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE grocery_sessions
            SET status = 'abandoned', completed_at = %s
            WHERE id = %s AND user_id = ANY(%s)
            RETURNING items_checked, items_total
            """,
            (datetime.now(timezone.utc), session_id, household_ids)
        )
        row = cur.fetchone()

    if not row:
        return {"error": "Session not found"}

    return {
        "session_id": session_id,
        "status": "abandoned",
        "items_checked": row[0],
        "items_total": row[1],
    }


def _add_items_to_pantry(user_id: int, items: List[Dict[str, Any]]) -> List[str]:
    """
    Add purchased items to user's pantry.

    Merges with existing pantry items, incrementing quantities.
    """
    profile = get_or_create_profile(user_id)
    pantry = profile.get("pantry") or {}
    pantry_items = pantry.get("items") or []

    added_items = []

    for item in items:
        item_name = item["name"].lower().strip()
        quantity = item.get("quantity")
        if quantity is None:
            continue  # A checked item with unknown amount cannot update inventory.
        unit = item.get("unit", "")

        # Check if item already exists in pantry
        found = False
        for pantry_item in pantry_items:
            if (pantry_item.get("name", "").lower() == item_name
                    and pantry_item.get("unit", "") == unit
                    and isinstance(pantry_item.get("quantity"), (int, float))):
                # Increment quantity
                pantry_item["quantity"] = pantry_item.get("quantity", 0) + quantity
                found = True
                break

        if not found:
            pantry_items.append({
                "name": item["name"],  # Keep original case
                "quantity": quantity,
                "unit": unit,
            })

        added_items.append(item["name"])

    # Update pantry in profile
    pantry["items"] = pantry_items
    pantry["last_updated"] = datetime.now(timezone.utc).isoformat()

    update_profile(user_id, {"pantry": pantry})

    return added_items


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

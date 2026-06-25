"""Household membership queries for shared data access."""
from typing import List, Optional

from gateway.db.connection import get_connection


def get_household_user_ids(user_id: int) -> List[int]:
    """Get all user IDs in the same household as the given user.

    Returns a list including the given user_id. If the user is not
    in any household, returns [user_id] (solo household).
    """
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """SELECT hm2.user_id
               FROM household_members hm1
               JOIN household_members hm2 ON hm1.household_id = hm2.household_id
               WHERE hm1.user_id = %s""",
            (user_id,),
        )
        rows = cur.fetchall()
    if rows:
        return [r[0] for r in rows]
    return [user_id]


def get_household_id_for_user(user_id: int) -> Optional[int]:
    """Get the household_id for a user, or None."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT household_id FROM household_members WHERE user_id = %s LIMIT 1",
            (user_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None

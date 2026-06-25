"""Household sharing API — invite partner, join, manage members.

Enables two-parent households to share meal plans, grocery sessions,
and chore schedules while keeping personal data (chat, memories) separate.
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from gateway.auth.dependencies import get_current_user
from gateway.db.connection import get_connection
from gateway.services import analytics
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/household", tags=["household-sharing"])

INVITE_EXPIRY_DAYS = 30
INVITE_BASE_URL = os.getenv("INVITE_BASE_URL", "https://zia-app.com/join")


def _get_user_household(user_id: int) -> Optional[dict]:
    """Get household membership for a user."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """SELECT hm.household_id, hm.role, h.user_id as owner_user_id
               FROM household_members hm
               JOIN households h ON h.id = hm.household_id
               WHERE hm.user_id = %s
               LIMIT 1""",
            (user_id,),
        )
        row = cur.fetchone()
        if row:
            return {"household_id": row[0], "role": row[1], "owner_user_id": row[2]}
    return None


def _touch_household(household_id: int) -> None:
    """Update household updated_at for polling-based sync."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "UPDATE households SET updated_at = NOW() WHERE id = %s",
            (household_id,),
        )


# --- Schemas ---

class InviteResponse(BaseModel):
    invite_code: str
    invite_url: str
    expires_at: str


class InvitePreview(BaseModel):
    household_id: int
    inviter_name: str
    member_count: int
    status: str
    expires_at: str


class MemberOut(BaseModel):
    user_id: int
    role: str
    joined_at: str


class HouseholdStatusResponse(BaseModel):
    household_id: int
    updated_at: str
    member_count: int


# --- Endpoints ---

@router.post("/invite", response_model=InviteResponse)
async def create_invite(user_id: int = Depends(get_current_user)):
    """Create an invite code for the user's household."""
    membership = _get_user_household(user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="No household found. Create a profile first.")

    if membership["role"] != "owner":
        raise HTTPException(status_code=403, detail="Only the household owner can create invites.")

    household_id = membership["household_id"]

    # Expire any existing pending invites for this household
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "UPDATE household_invites SET status = 'expired' WHERE household_id = %s AND status = 'pending'",
            (household_id,),
        )

    # Generate unique 8-char code
    code = secrets.token_urlsafe(6)[:8].upper()
    expires = datetime.now(timezone.utc) + timedelta(days=INVITE_EXPIRY_DAYS)

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """INSERT INTO household_invites (household_id, invite_code, created_by, expires_at)
               VALUES (%s, %s, %s, %s)""",
            (household_id, code, user_id, expires),
        )

    analytics.capture(user_id, "household_invite_created", {"household_id": household_id})

    return InviteResponse(
        invite_code=code,
        invite_url=f"{INVITE_BASE_URL}/{code}",
        expires_at=expires.isoformat(),
    )


@router.get("/invite/{code}", response_model=InvitePreview)
async def preview_invite(code: str):
    """Preview an invite (no auth required — for pre-sign-in preview)."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """SELECT hi.household_id, hi.status, hi.expires_at, hi.created_by,
                      (SELECT COUNT(*) FROM household_members WHERE household_id = hi.household_id) as member_count
               FROM household_invites hi
               WHERE hi.invite_code = %s""",
            (code,),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Invite not found")

    household_id, status, expires_at, created_by, member_count = row

    if status != "pending":
        raise HTTPException(status_code=410, detail=f"Invite is {status}")

    if datetime.now(timezone.utc) > (expires_at.replace(tzinfo=timezone.utc) if expires_at.tzinfo is None else expires_at):
        raise HTTPException(status_code=410, detail="Invite has expired")

    # Get inviter name from profile
    inviter_name = "A Zia family"
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT household->>'adults' FROM user_profiles WHERE user_id = %s",
            (created_by,),
        )
        profile_row = cur.fetchone()
        if profile_row and profile_row[0]:
            import json
            try:
                adults = json.loads(profile_row[0])
                if adults and isinstance(adults, list) and len(adults) > 0:
                    inviter_name = adults[0].get("name", "A Zia family")
            except (json.JSONDecodeError, TypeError):
                pass

    return InvitePreview(
        household_id=household_id,
        inviter_name=inviter_name,
        member_count=member_count,
        status=status,
        expires_at=expires_at.isoformat(),
    )


@router.post("/join/{code}")
async def join_household(code: str, user_id: int = Depends(get_current_user)):
    """Accept an invite and join a household."""
    # Check if user already in a household
    existing = _get_user_household(user_id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail="You're already in a household. Leave your current household first.",
        )

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT id, household_id, status, expires_at FROM household_invites WHERE invite_code = %s",
            (code,),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Invite not found")

    invite_id, household_id, status, expires_at = row

    if status != "pending":
        raise HTTPException(status_code=410, detail=f"Invite is {status}")

    exp = expires_at.replace(tzinfo=timezone.utc) if expires_at.tzinfo is None else expires_at
    if datetime.now(timezone.utc) > exp:
        raise HTTPException(status_code=410, detail="Invite has expired")

    # Add user to household
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "INSERT INTO household_members (household_id, user_id, role) VALUES (%s, %s, 'member')",
            (household_id, user_id),
        )
        # Mark invite as accepted
        cur.execute(
            "UPDATE household_invites SET status = 'accepted', accepted_by = %s, accepted_at = NOW() WHERE id = %s",
            (user_id, invite_id),
        )

    _touch_household(household_id)

    analytics.capture(user_id, "household_joined", {"household_id": household_id})

    return {"status": "joined", "household_id": household_id}


@router.get("/members", response_model=list[MemberOut])
async def list_members(user_id: int = Depends(get_current_user)):
    """List members of the user's household."""
    membership = _get_user_household(user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="No household found")

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT user_id, role, joined_at FROM household_members WHERE household_id = %s ORDER BY joined_at",
            (membership["household_id"],),
        )
        rows = cur.fetchall()

    return [MemberOut(user_id=r[0], role=r[1], joined_at=r[2].isoformat()) for r in rows]


@router.delete("/members/{target_user_id}", status_code=204)
async def remove_member(target_user_id: int, user_id: int = Depends(get_current_user)):
    """Remove a member from the household (owner only)."""
    membership = _get_user_household(user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="No household found")

    if membership["role"] != "owner":
        raise HTTPException(status_code=403, detail="Only the owner can remove members")

    if target_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot remove yourself. Transfer ownership first.")

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "DELETE FROM household_members WHERE household_id = %s AND user_id = %s AND role != 'owner'",
            (membership["household_id"], target_user_id),
        )

    _touch_household(membership["household_id"])

    analytics.capture(user_id, "household_member_removed", {"removed_user_id": target_user_id})


@router.post("/leave")
async def leave_household(user_id: int = Depends(get_current_user)):
    """Leave the current household (members only, not owner)."""
    membership = _get_user_household(user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="No household found")

    if membership["role"] == "owner":
        raise HTTPException(status_code=400, detail="Owners cannot leave. Remove all members first or delete the household.")

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "DELETE FROM household_members WHERE household_id = %s AND user_id = %s",
            (membership["household_id"], user_id),
        )

    _touch_household(membership["household_id"])

    analytics.capture(user_id, "household_left", {"household_id": membership["household_id"]})

    return {"status": "left"}


@router.get("/status", response_model=HouseholdStatusResponse)
async def household_status(user_id: int = Depends(get_current_user)):
    """Get household sync status (polled by clients for real-time-ish updates)."""
    membership = _get_user_household(user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="No household found")

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """SELECT h.updated_at,
                      (SELECT COUNT(*) FROM household_members WHERE household_id = h.id)
               FROM households h WHERE h.id = %s""",
            (membership["household_id"],),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Household not found")

    return HouseholdStatusResponse(
        household_id=membership["household_id"],
        updated_at=row[0].isoformat() if row[0] else "",
        member_count=row[1],
    )

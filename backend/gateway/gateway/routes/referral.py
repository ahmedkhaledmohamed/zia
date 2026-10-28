"""Referral program API — invite a family, both get 1 month of Plus free.

Generates unique referral codes, handles redemption with self-referral
protection, and tracks reward status for both parties.
"""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from gateway.auth.dependencies import get_current_user
from gateway.db.connection import get_connection
from gateway.services import analytics
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/referral", tags=["referral"])


# --- Schemas ---

class ReferralCodeResponse(BaseModel):
    referral_code: str


class RedeemRequest(BaseModel):
    code: str


class RedeemResponse(BaseModel):
    status: str
    referrer_rewarded: bool
    referee_rewarded: bool


class ReferralStatsResponse(BaseModel):
    total_sent: int
    total_redeemed: int
    months_earned: int


# --- Endpoints ---

@router.get("/code", response_model=ReferralCodeResponse)
async def get_referral_code(user_id: int = Depends(get_current_user)):
    """Get or create user's unique referral code."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT referral_code FROM referrals WHERE referrer_user_id = %s AND status = 'pending' LIMIT 1",
            (user_id,),
        )
        row = cur.fetchone()

    if row:
        return ReferralCodeResponse(referral_code=row[0])

    # Generate unique 8-char alphanumeric code
    code = secrets.token_urlsafe(6)[:8].upper()

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "INSERT INTO referrals (referrer_user_id, referral_code) VALUES (%s, %s)",
            (user_id, code),
        )

    analytics.capture(user_id, "referral_code_created", {"code": code})

    return ReferralCodeResponse(referral_code=code)


@router.post("/redeem", response_model=RedeemResponse)
async def redeem_referral(body: RedeemRequest, user_id: int = Depends(get_current_user)):
    """Redeem a referral code. Both parties get reward."""
    code = body.code.strip().upper()

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT id, referrer_user_id, status FROM referrals WHERE referral_code = %s",
            (code,),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Referral code not found")

    referral_id, referrer_user_id, status = row

    if referrer_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot redeem your own referral code")

    if status != "pending":
        raise HTTPException(status_code=409, detail=f"Referral code already {status}")

    now = datetime.now(timezone.utc)

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """UPDATE referrals
               SET referee_user_id = %s,
                   status = 'redeemed',
                   referrer_rewarded = true,
                   referee_rewarded = true,
                   redeemed_at = %s
               WHERE id = %s""",
            (user_id, now, referral_id),
        )

    analytics.capture(user_id, "referral_redeemed", {
        "code": code,
        "referrer_user_id": referrer_user_id,
    })
    analytics.capture(referrer_user_id, "referral_reward_earned", {
        "code": code,
        "referee_user_id": user_id,
    })

    logger.info(
        "referral_redeemed",
        referral_id=referral_id,
        referrer_user_id=referrer_user_id,
        referee_user_id=user_id,
    )

    return RedeemResponse(
        status="redeemed",
        referrer_rewarded=True,
        referee_rewarded=True,
    )


@router.get("/stats", response_model=ReferralStatsResponse)
async def referral_stats(user_id: int = Depends(get_current_user)):
    """Get referral stats: total sent, redeemed, months earned."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM referrals WHERE referrer_user_id = %s",
            (user_id,),
        )
        total_sent = cur.fetchone()[0]

    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM referrals WHERE referrer_user_id = %s AND status = 'redeemed'",
            (user_id,),
        )
        total_redeemed = cur.fetchone()[0]

    # Each redeemed referral earns 1 month for the referrer
    months_earned = total_redeemed

    return ReferralStatsResponse(
        total_sent=total_sent,
        total_redeemed=total_redeemed,
        months_earned=months_earned,
    )

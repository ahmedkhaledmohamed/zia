"""Webhook endpoints for third-party integrations.

Handles RevenueCat subscription events to sync user tier with the backend.
"""
import os
import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from gateway.db.connection import get_connection
from gateway.observability.logging import get_logger
from gateway.services import analytics

logger = get_logger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

REVENUECAT_WEBHOOK_AUTH = os.getenv("REVENUECAT_WEBHOOK_AUTH", "")


def _verify_revenuecat_auth(request: Request) -> None:
    """Verify the RevenueCat webhook authorization header."""
    if not REVENUECAT_WEBHOOK_AUTH:
        # No auth key configured — skip verification in development
        logger.warning("revenuecat_webhook_no_auth", msg="REVENUECAT_WEBHOOK_AUTH not set, skipping verification")
        return

    auth_header = request.headers.get("Authorization", "")
    expected = f"Bearer {REVENUECAT_WEBHOOK_AUTH}"
    if auth_header != expected:
        logger.warning("revenuecat_webhook_auth_failed")
        raise HTTPException(status_code=401, detail="Invalid webhook authorization")


def _resolve_user_id(app_user_id: str) -> Optional[int]:
    """Map RevenueCat app_user_id to our internal user_id.

    RevenueCat stores the app_user_id we set during Purchases.logIn().
    We use our numeric user_id as the app_user_id.
    """
    try:
        return int(app_user_id)
    except (ValueError, TypeError):
        # Anonymous or non-numeric ID — can't map
        logger.warning("revenuecat_unknown_user", app_user_id=app_user_id)
        return None


def _update_user_tier(user_id: int, tier: str) -> None:
    """Update the user's tier in user_profiles.preferences."""
    with get_connection() as _conn, _conn.cursor() as cur:
        # Ensure profile exists
        cur.execute("SELECT touch_user_profile(%s)", (user_id,))

        # Update tier in preferences JSONB (merge, don't replace)
        cur.execute("""
            UPDATE user_profiles
            SET preferences = COALESCE(preferences, '{}'::jsonb) || %s::jsonb,
                updated_at = NOW()
            WHERE user_id = %s
        """, (json.dumps({"tier": tier}), user_id))

    logger.info("user_tier_updated", user_id=user_id, tier=tier)


# RevenueCat event types we handle
# See: https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields
TIER_EVENTS = {
    "INITIAL_PURCHASE",
    "RENEWAL",
    "PRODUCT_CHANGE",
    "UNCANCELLATION",
}

# Map product IDs to tiers (M-PAY.4)
PRODUCT_TIER_MAP = {
    "zia_plus_monthly": "plus",
    "zia_plus_annual": "plus",
    "zia_pro_monthly": "pro",
    "zia_pro_annual": "pro",
    "zia_founder_lifetime": "founder",
}

DOWNGRADE_EVENTS = {
    "EXPIRATION",
    "BILLING_ISSUE",  # Grace period — we'll keep premium for now but log
}

CANCEL_EVENTS = {
    "CANCELLATION",  # Cancellation — keep premium until period end
}


@router.post("/revenuecat")
async def revenuecat_webhook(request: Request):
    """
    Handle RevenueCat subscription webhook events.

    RevenueCat sends events for purchases, renewals, cancellations, and
    expirations. We use these to sync the user's tier in our database.

    Returns 200 OK on success (RevenueCat retries on non-200).
    """
    _verify_revenuecat_auth(request)

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    event = body.get("event", {})
    event_type = event.get("type", "UNKNOWN")
    app_user_id = event.get("app_user_id", "")
    product_id = event.get("product_id", "")
    entitlement_ids = event.get("entitlement_ids", [])

    logger.info(
        "revenuecat_webhook_received",
        event_type=event_type,
        app_user_id=app_user_id,
        product_id=product_id,
        entitlement_ids=entitlement_ids,
    )

    user_id = _resolve_user_id(app_user_id)
    if not user_id:
        # Can't map to a user — acknowledge the webhook but don't process
        return {"status": "ok", "message": "unknown user, skipped"}

    # Determine new tier based on event type
    if event_type in TIER_EVENTS:
        # Map product ID to tier; fall back to "plus" for unknown products
        new_tier = PRODUCT_TIER_MAP.get(product_id, "plus")

        # Legacy fallback: check for founder in product name
        if new_tier == "plus" and "founder" in product_id.lower():
            new_tier = "founder"

        _update_user_tier(user_id, new_tier)

        analytics.capture(user_id, "subscription_event", {
            "event_type": event_type,
            "product_id": product_id,
            "tier": new_tier,
        })

    elif event_type == "EXPIRATION":
        _update_user_tier(user_id, "free")

        analytics.capture(user_id, "subscription_event", {
            "event_type": event_type,
            "product_id": product_id,
            "tier": "free",
        })

    elif event_type == "CANCELLATION":
        # User cancelled but subscription is still active until period end.
        # Don't downgrade yet — EXPIRATION will fire at period end.
        logger.info(
            "revenuecat_cancellation",
            user_id=user_id,
            product_id=product_id,
            msg="Tier unchanged until expiration",
        )

        analytics.capture(user_id, "subscription_event", {
            "event_type": event_type,
            "product_id": product_id,
            "tier": "pending_expiration",
        })

    elif event_type == "BILLING_ISSUE":
        # Grace period — keep premium active but log a warning
        logger.warning(
            "revenuecat_billing_issue",
            user_id=user_id,
            product_id=product_id,
        )

        analytics.capture(user_id, "subscription_event", {
            "event_type": event_type,
            "product_id": product_id,
            "tier": "billing_issue",
        })

    else:
        logger.info("revenuecat_event_ignored", event_type=event_type)

    return {"status": "ok"}

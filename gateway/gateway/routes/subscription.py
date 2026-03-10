"""Subscription and paywall API endpoints.

Provides server-driven paywall configuration and quota pre-checks
for the iOS paywall UI (M2.2). This allows updating paywall content,
feature lists, and legal text without requiring an app update.
"""
import os
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from gateway.db.session import SessionLocal
from gateway.auth.dependencies import get_current_user
from gateway.usage_limits import check_weekly_quota
from gateway.services.usage_summary import get_user_tier, USAGE_TIERS, DEFAULT_TIER
from gateway.services import analytics
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/subscription", tags=["subscription"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Paywall Configuration (server-driven) ---

# Feature list shown on the paywall screen
PAYWALL_FEATURES = [
    {"icon": "fork.knife", "title": "Unlimited meal plans", "free_limit": "5/week"},
    {"icon": "moon.stars.fill", "title": "Unlimited routines", "free_limit": "5/week"},
    {"icon": "bookmark.fill", "title": "Unlimited saved items", "free_limit": "5/week"},
    {"icon": "arrow.triangle.swap", "title": "Smart substitutions", "free_limit": None},
    {"icon": "doc.text.fill", "title": "Export plans as PDF", "free_limit": None},
    {"icon": "brain.head.profile", "title": "Priority AI (Claude)", "free_limit": None},
    {"icon": "refrigerator.fill", "title": "Pantry-aware filtering", "free_limit": None},
]

# Legal URLs required by Apple
TERMS_URL = os.getenv(
    "TERMS_URL",
    "https://parenting-assistant-platform-39b47.ondigitalocean.app/support"
)
PRIVACY_URL = os.getenv(
    "PRIVACY_URL",
    "https://parenting-assistant-platform-39b47.ondigitalocean.app/privacy"
)

# Apple-required disclosure text
APPLE_DISCLOSURE = (
    "Payment will be charged to your Apple ID account at confirmation of purchase. "
    "Subscription automatically renews unless it is canceled at least 24 hours before "
    "the end of the current period. Your account will be charged for renewal within "
    "24 hours prior to the end of the current period. You can manage and cancel your "
    "subscriptions by going to your account settings on the App Store after purchase."
)


class PaywallFeature(BaseModel):
    icon: str
    title: str
    free_limit: Optional[str] = None


class PaywallConfigResponse(BaseModel):
    features: List[PaywallFeature]
    terms_url: str
    privacy_url: str
    apple_disclosure: str
    default_plan: str  # "annual" or "monthly"
    cta_text: str
    restore_text: str
    headline: str
    subheadline: str


class QuotaCheckResponse(BaseModel):
    tier: str
    is_premium: bool
    action: str
    allowed: bool
    limit: int
    used: int
    remaining: int
    resets_at: str
    banner_text: Optional[str] = None
    show_banner: bool = False
    show_exhausted: bool = False


class QuotaPreflightResponse(BaseModel):
    tier: str
    is_premium: bool
    quotas: Dict[str, Any]
    banner_text: Optional[str] = None
    show_paywall_prompt: bool = False


@router.get("/config", response_model=PaywallConfigResponse)
async def get_paywall_config():
    """
    Get paywall UI configuration.

    Returns feature list, legal URLs, and display text for the paywall screen.
    No auth required — this is public configuration.
    """
    return PaywallConfigResponse(
        features=[PaywallFeature(**f) for f in PAYWALL_FEATURES],
        terms_url=TERMS_URL,
        privacy_url=PRIVACY_URL,
        apple_disclosure=APPLE_DISCLOSURE,
        default_plan="annual",
        cta_text="Continue",
        restore_text="Restore Purchases",
        headline="Unlock Zia",
        subheadline="Get unlimited access to all features",
    )


@router.get("/quota-check", response_model=QuotaCheckResponse)
async def check_quota(
    action: str = "ai_plans",
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Check quota for a specific action before proceeding.

    Used by iOS to decide whether to show PaywallBanner,
    QuotaExhaustedView, or proceed normally.

    Args:
        action: One of "ai_plans", "chat_messages", "saved_artifacts"

    Returns:
        Quota status with display hints (banner_text, show_banner, show_exhausted)
    """
    if action not in ("ai_plans", "chat_messages", "saved_artifacts"):
        raise HTTPException(status_code=400, detail="Invalid action type")

    quota = check_weekly_quota(db, user_id, action)

    # Determine display hints
    banner_text = None
    show_banner = False
    show_exhausted = False

    if not quota["is_premium"]:
        remaining = quota["remaining"]
        limit = quota["limit"]

        if remaining <= 0:
            show_exhausted = True
            action_labels = {
                "ai_plans": "meal plans",
                "chat_messages": "messages",
                "saved_artifacts": "saved items",
            }
            label = action_labels.get(action, "items")
            banner_text = f"You've used all {limit} free {label} this week."
        elif remaining <= 2:
            show_banner = True
            action_labels = {
                "ai_plans": f"{remaining} free meal plan{'s' if remaining != 1 else ''} left this week",
                "chat_messages": f"{remaining} free message{'s' if remaining != 1 else ''} left this week",
                "saved_artifacts": f"{remaining} free save{'s' if remaining != 1 else ''} left this week",
            }
            banner_text = action_labels.get(action, f"{remaining} remaining")

    analytics.capture(user_id, "quota_check", {
        "action": action,
        "tier": quota["tier"],
        "remaining": quota["remaining"],
        "show_banner": show_banner,
        "show_exhausted": show_exhausted,
    })

    return QuotaCheckResponse(
        tier=quota["tier"],
        is_premium=quota["is_premium"],
        action=action,
        allowed=quota["allowed"],
        limit=quota["limit"],
        used=quota["used"],
        remaining=quota["remaining"],
        resets_at=quota["resets_at"],
        banner_text=banner_text,
        show_banner=show_banner,
        show_exhausted=show_exhausted,
    )


@router.get("/preflight", response_model=QuotaPreflightResponse)
async def subscription_preflight(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Pre-flight check returning all quota statuses at once.

    Called on app launch or when entering a feature screen to get
    a complete picture of the user's subscription state and quotas.
    """
    tier = get_user_tier(user_id, db)
    is_premium = tier in ("premium", "founder")

    quotas = {}
    lowest_remaining = float("inf")
    for action in ("ai_plans", "chat_messages", "saved_artifacts"):
        q = check_weekly_quota(db, user_id, action)
        quotas[action] = {
            "allowed": q["allowed"],
            "limit": q["limit"],
            "used": q["used"],
            "remaining": q["remaining"],
        }
        if q["limit"] > 0 and q["remaining"] < lowest_remaining:
            lowest_remaining = q["remaining"]

    # Generate a banner hint for the home screen
    banner_text = None
    show_paywall_prompt = False

    if not is_premium:
        ai_remaining = quotas["ai_plans"]["remaining"]
        ai_limit = quotas["ai_plans"]["limit"]
        if ai_remaining <= 0:
            banner_text = f"You've used all {ai_limit} free meal plans this week. Upgrade for unlimited."
            show_paywall_prompt = True
        elif ai_remaining <= 2:
            banner_text = f"{ai_remaining} free meal plan{'s' if ai_remaining != 1 else ''} remaining this week."
            show_paywall_prompt = True

    return QuotaPreflightResponse(
        tier=tier,
        is_premium=is_premium,
        quotas=quotas,
        banner_text=banner_text,
        show_paywall_prompt=show_paywall_prompt,
    )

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
from gateway.usage_limits import check_weekly_quota, can_access_feature, can_access_agent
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

# Feature list shown on the paywall screen (per-tier)
PAYWALL_FEATURES = [
    {"icon": "fork.knife", "title": "Meal plans per week", "free": "5", "plus": "25", "pro": "Unlimited"},
    {"icon": "bubble.left.and.bubble.right.fill", "title": "Chat messages per week", "free": "10", "plus": "50", "pro": "Unlimited"},
    {"icon": "bookmark.fill", "title": "Saved artifacts per week", "free": "5", "plus": "25", "pro": "Unlimited"},
    {"icon": "paintpalette.fill", "title": "All 8 agents", "free": "3 core", "plus": "All 8", "pro": "All 8"},
    {"icon": "figure.run", "title": "Routine Run Mode", "free": None, "plus": "check", "pro": "check"},
    {"icon": "cart.fill", "title": "Grocery Shopping Mode", "free": None, "plus": "check", "pro": "check"},
    {"icon": "calendar.badge.clock", "title": "Weekly Review", "free": None, "plus": "check", "pro": "check"},
    {"icon": "lightbulb.fill", "title": "Proactive Suggestions", "free": None, "plus": "check", "pro": "check"},
    {"icon": "brain.head.profile", "title": "Priority AI (Claude)", "free": None, "plus": None, "pro": "check"},
    {"icon": "doc.text.fill", "title": "PDF Export", "free": None, "plus": None, "pro": "check"},
    {"icon": "calendar", "title": "Calendar Sync", "free": None, "plus": None, "pro": "check"},
]

# Tier pricing for paywall display
TIER_PRICING = {
    "plus": {
        "monthly_price": "$4.99",
        "annual_price": "$39.99",
        "annual_savings": "33%",
        "product_ids": {"monthly": "zia_plus_monthly", "annual": "zia_plus_annual"},
    },
    "pro": {
        "monthly_price": "$9.99",
        "annual_price": "$79.99",
        "annual_savings": "33%",
        "product_ids": {"monthly": "zia_pro_monthly", "annual": "zia_pro_annual"},
    },
    "founder": {
        "lifetime_price": "$79.99",
        "product_ids": {"lifetime": "zia_founder_lifetime"},
    },
}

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
    free: Optional[str] = None
    plus: Optional[str] = None
    pro: Optional[str] = None


class TierPricing(BaseModel):
    monthly_price: Optional[str] = None
    annual_price: Optional[str] = None
    annual_savings: Optional[str] = None
    lifetime_price: Optional[str] = None
    product_ids: Dict[str, str]


class PaywallConfigResponse(BaseModel):
    features: List[PaywallFeature]
    tiers: Dict[str, TierPricing]
    terms_url: str
    privacy_url: str
    apple_disclosure: str
    default_plan: str  # "annual" or "monthly"
    default_tier: str  # "plus" — the recommended tier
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
        tiers={k: TierPricing(**v) for k, v in TIER_PRICING.items()},
        terms_url=TERMS_URL,
        privacy_url=PRIVACY_URL,
        apple_disclosure=APPLE_DISCLOSURE,
        default_plan="annual",
        default_tier="plus",
        cta_text="Continue",
        restore_text="Restore Purchases",
        headline="Unlock Zia",
        subheadline="All 8 agents, unlimited plans, and more",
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


class CanAccessResponse(BaseModel):
    allowed: bool
    tier: str
    required_tier: Optional[str] = None
    upgrade_message: Optional[str] = None


@router.get("/can-access", response_model=CanAccessResponse)
async def check_feature_access(
    feature: Optional[str] = None,
    agent: Optional[str] = None,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Check if user's tier allows access to a specific feature or agent.

    Query params (provide one):
        feature: e.g. "routine_run", "grocery_shopping", "pdf_export"
        agent: e.g. "activities", "school", "health", "events", "travel"

    Returns whether access is allowed, and if not, which tier is required.
    """
    if feature:
        result = can_access_feature(user_id, feature, db)
    elif agent:
        result = can_access_agent(user_id, agent, db)
    else:
        raise HTTPException(status_code=400, detail="Provide 'feature' or 'agent' query param")

    return CanAccessResponse(**result)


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
    is_premium = tier in ("plus", "pro", "premium", "founder")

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

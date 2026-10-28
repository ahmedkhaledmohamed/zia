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

# All features are included. Retain the response shape for older clients,
# but expose no purchase products or obsolete paid feature comparisons.
PAYWALL_FEATURES = [
    {"icon": "fork.knife", "title": "Meal planning", "free": "Included"},
    {"icon": "cart.fill", "title": "Grocery shopping", "free": "Included"},
    {"icon": "figure.run", "title": "Routine Run Mode", "free": "Included"},
    {"icon": "bubble.left.and.bubble.right.fill", "title": "Family assistance", "free": "Included"},
]
TIER_PRICING = {}

# Legal URLs required by Apple
TERMS_URL = os.getenv(
    "TERMS_URL",
    "https://parenting-assistant-api.vercel.app/support"
)
PRIVACY_URL = os.getenv(
    "PRIVACY_URL",
    "https://parenting-assistant-api.vercel.app/privacy"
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
    purchases_enabled: bool = False
    all_features_included: bool = True
    default_plan: str
    default_tier: str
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
        apple_disclosure="",
        default_plan="",
        default_tier="free",
        cta_text="Continue",
        restore_text="",
        headline="All Features Included",
        subheadline="Zia is free to use. No subscription is required.",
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
    # All features are free — always return unlimited
    unlimited = {"allowed": True, "limit": -1, "used": 0, "remaining": -1}
    return QuotaPreflightResponse(
        tier="free",
        is_premium=True,
        quotas={
            "ai_plans": unlimited,
            "chat_messages": unlimited,
            "saved_artifacts": unlimited,
        },
        banner_text=None,
        show_paywall_prompt=False,
    )

"""
Usage quota enforcement for preventing abuse and managing costs.

Supports:
- Monthly quota (legacy, configurable via USER_MONTHLY_QUOTA)
- Weekly per-action quotas by tier (M2.1: free vs premium vs founder)
"""

import os
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from gateway.db.models import AgentRun
from gateway.services.usage_summary import get_user_tier, USAGE_TIERS, DEFAULT_TIER


# Default quotas (configurable via env vars)
DEFAULT_MONTHLY_QUOTA = int(os.getenv("USER_MONTHLY_QUOTA", "1000"))


def _week_start() -> datetime:
    """Return Monday 00:00 UTC of the current week."""
    now = datetime.utcnow()
    # Monday = 0 in weekday()
    days_since_monday = now.weekday()
    monday = now - timedelta(days=days_since_monday)
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _next_week_start() -> datetime:
    """Return Monday 00:00 UTC of next week."""
    return _week_start() + timedelta(days=7)


def check_user_quota(db: Session, user_id: int) -> dict:
    """
    Check if user has remaining quota for this month (legacy).

    Returns:
        {
            "allowed": bool,
            "quota": int,
            "used": int,
            "remaining": int,
            "reset_date": str
        }
    """
    # Calculate start of current month
    now = datetime.utcnow()
    month_start = datetime(now.year, now.month, 1)

    # Count runs this month
    runs_this_month = db.query(func.count(AgentRun.id)).filter(
        AgentRun.user_id == user_id,
        AgentRun.created_at >= month_start
    ).scalar() or 0

    quota = DEFAULT_MONTHLY_QUOTA
    remaining = max(0, quota - runs_this_month)
    allowed = remaining > 0

    # Calculate reset date (first day of next month)
    if now.month == 12:
        reset_date = datetime(now.year + 1, 1, 1)
    else:
        reset_date = datetime(now.year, now.month + 1, 1)

    return {
        "allowed": allowed,
        "quota": quota,
        "used": runs_this_month,
        "remaining": remaining,
        "reset_date": reset_date.isoformat()
    }


def check_weekly_quota(db: Session, user_id: int, action_type: str = "ai_plans") -> dict:
    """
    Check if user has remaining weekly quota for a specific action.

    Tier-based quotas:
    - free: 5 AI plans/week, 10 chat messages/week, 5 saved artifacts
    - premium: unlimited
    - founder: unlimited

    Args:
        db: Database session
        user_id: User ID
        action_type: One of "ai_plans", "chat_messages", "saved_artifacts"

    Returns:
        {
            "allowed": bool,
            "tier": str,
            "is_premium": bool,
            "limit": int (-1 = unlimited),
            "used": int,
            "remaining": int (-1 = unlimited),
            "resets_at": str (ISO datetime)
        }
    """
    tier = get_user_tier(user_id, db)
    tier_data = USAGE_TIERS.get(tier, USAGE_TIERS[DEFAULT_TIER])
    weekly_limits = tier_data.get("weekly_limits", {})
    limit = weekly_limits.get(action_type, 5)

    is_premium = tier in ("premium", "founder")

    # Unlimited tiers always allowed
    if limit < 0:
        return {
            "allowed": True,
            "tier": tier,
            "is_premium": is_premium,
            "limit": -1,
            "used": 0,
            "remaining": -1,
            "resets_at": _next_week_start().isoformat() + "Z",
        }

    # Count usage this week
    week_start = _week_start()

    if action_type == "ai_plans":
        used = db.query(func.count(AgentRun.id)).filter(
            AgentRun.user_id == user_id,
            AgentRun.created_at >= week_start,
        ).scalar() or 0
    elif action_type == "chat_messages":
        # Chat messages also tracked as AgentRun with graph='chat' or 'generic'
        used = db.query(func.count(AgentRun.id)).filter(
            AgentRun.user_id == user_id,
            AgentRun.created_at >= week_start,
            AgentRun.graph.in_(["chat", "generic", "general"]),
        ).scalar() or 0
    elif action_type == "saved_artifacts":
        # Count artifacts saved this week
        try:
            from gateway.db.models import Artifact
            used = db.query(func.count(Artifact.id)).filter(
                Artifact.user_id == user_id,
                Artifact.created_at >= week_start,
            ).scalar() or 0
        except Exception:
            used = 0
    else:
        used = 0

    remaining = max(0, limit - used)
    allowed = remaining > 0

    return {
        "allowed": allowed,
        "tier": tier,
        "is_premium": is_premium,
        "limit": limit,
        "used": used,
        "remaining": remaining,
        "resets_at": _next_week_start().isoformat() + "Z",
    }

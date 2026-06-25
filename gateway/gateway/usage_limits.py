"""
Usage quota enforcement — currently all features are free/unlimited.

The tier infrastructure is preserved for analytics but all gates return allowed.
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session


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
    """Always allowed — no monthly quota enforcement."""
    return {
        "allowed": True,
        "quota": -1,
        "used": 0,
        "remaining": -1,
        "reset_date": "",
    }


def check_weekly_quota(db: Session, user_id: int, action_type: str = "ai_plans") -> dict:
    """Always allowed — no weekly quota enforcement."""
    return {
        "allowed": True,
        "tier": "free",
        "is_premium": True,
        "limit": -1,
        "used": 0,
        "remaining": -1,
        "resets_at": (_next_week_start().isoformat() + "Z"),
    }


def use_priority_ai(user_id: int, db: Session) -> bool:
    """All users get priority AI."""
    return True


def can_access_agent(user_id: int, agent: str, db: Session) -> dict:
    """All agents are accessible."""
    return {"allowed": True, "tier": "free", "required_tier": None, "upgrade_message": None}


def can_access_feature(user_id: int, feature: str, db: Session) -> dict:
    """All features are accessible."""
    return {"allowed": True, "tier": "free", "required_tier": None, "upgrade_message": None}

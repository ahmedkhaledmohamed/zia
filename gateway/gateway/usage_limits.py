"""
Usage quota enforcement for preventing abuse and managing costs.

Default limits:
- Free tier: 10 requests per month
- Can be overridden per user in database (future)
"""

import os
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from gateway.db.models import AgentRun


# Default quotas (configurable via env vars)
DEFAULT_MONTHLY_QUOTA = int(os.getenv("USER_MONTHLY_QUOTA", "1000"))  # Increased from 10 for development


def check_user_quota(db: Session, user_id: int) -> dict:
    """
    Check if user has remaining quota for this month.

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

    # TODO: Fetch per-user quota from database (future enhancement)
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

"""
Usage tracking and summary service for Step 39.

This module provides functions to aggregate user usage data including:
- Total requests, tokens, and costs
- Per-intent breakdown
- Time-based filtering
- Tier information (informational only, not enforced)
"""
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from gateway.db.models import AgentRun, User
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

# Usage tiers configuration (M-PAY.4: 4-tier model)
# Note: max_tokens is the primary limit shown to users
# max_cost_cents is kept for admin dashboard only
# Weekly quotas enforced per tier
USAGE_TIERS = {
    "free": {
        "display_name": "Free",
        "max_requests": 500,
        "max_tokens": 200000,  # 200k tokens
        "max_cost_cents": 1000,  # Admin only
        "description": "5 plans & 10 messages per week",
        "weekly_limits": {
            "ai_plans": 5,
            "chat_messages": 10,
            "saved_artifacts": 5,
        },
        "priority_ai": False,
        "allowed_agents": ["meals", "routines", "chores"],
        "features": [],
    },
    "plus": {
        "display_name": "Plus",
        "max_requests": 5000,
        "max_tokens": 2000000,  # 2M tokens
        "max_cost_cents": 10000,
        "description": "25 plans & 50 messages per week",
        "weekly_limits": {
            "ai_plans": 25,
            "chat_messages": 50,
            "saved_artifacts": 25,
        },
        "priority_ai": False,
        "allowed_agents": "all",
        "features": [
            "routine_run", "grocery_shopping", "weekly_review",
            "proactive_suggestions", "briefing_actions",
        ],
    },
    "pro": {
        "display_name": "Pro",
        "max_requests": 999999,
        "max_tokens": 999999999,
        "max_cost_cents": 999999,
        "description": "Unlimited usage",
        "weekly_limits": {
            "ai_plans": -1,       # -1 = unlimited
            "chat_messages": -1,
            "saved_artifacts": -1,
        },
        "priority_ai": True,
        "allowed_agents": "all",
        "features": [
            "routine_run", "grocery_shopping", "weekly_review",
            "proactive_suggestions", "briefing_actions",
            "pdf_export", "custom_duration", "calendar_sync",
        ],
    },
    "founder": {
        "display_name": "Founder",
        "max_requests": 999999,
        "max_tokens": 999999999,
        "max_cost_cents": 999999,
        "description": "Unlimited usage for early supporters",
        "weekly_limits": {
            "ai_plans": -1,
            "chat_messages": -1,
            "saved_artifacts": -1,
        },
        "priority_ai": True,
        "allowed_agents": "all",
        "features": [
            "routine_run", "grocery_shopping", "weekly_review",
            "proactive_suggestions", "briefing_actions",
            "pdf_export", "custom_duration", "calendar_sync",
        ],
    },
}

# Keep "premium" as an alias for "pro" during migration
USAGE_TIERS["premium"] = USAGE_TIERS["pro"]

# Default tier for all users
DEFAULT_TIER = "free"


# --- M2.4: Founder tier slot tracking ---

FOUNDER_LIMIT = int(os.getenv("FOUNDER_LIMIT", "100"))


def get_founder_count() -> int:
    """Count users with tier = 'founder' in user_profiles."""
    try:
        from gateway.db.connection import get_connection
        with get_connection() as _conn, _conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM user_profiles WHERE preferences->>'tier' = 'founder'"
            )
            row = cur.fetchone()
            return row[0] if row else 0
    except Exception:
        return 0


def is_founder_available() -> bool:
    """Return True if founder slots are still available."""
    return get_founder_count() < FOUNDER_LIMIT


def get_founder_slots_remaining() -> int:
    """Return number of founder slots remaining."""
    return max(0, FOUNDER_LIMIT - get_founder_count())


def get_user_tier(user_id: int, db: Session = None) -> str:
    """
    Get the usage tier for a user from their profile.

    Reads `preferences.tier` from user_profiles. Falls back to DEFAULT_TIER
    if not set or on any error.

    Args:
        user_id: User ID
        db: Database session (optional, unused — uses raw psycopg)

    Returns:
        Tier name (e.g., "free", "premium", "founder")
    """
    try:
        from gateway.db.connection import get_connection
        with get_connection() as _conn, _conn.cursor() as cur:
            cur.execute(
                "SELECT preferences->>'tier' FROM user_profiles WHERE user_id = %s",
                (user_id,),
            )
            row = cur.fetchone()
            if row and row[0] and row[0] in USAGE_TIERS:
                return row[0]
    except Exception:
        pass
    return DEFAULT_TIER


def get_intent_from_graph(graph: str) -> str:
    """
    Map graph/mode to a user-friendly intent name.

    Args:
        graph: The graph/mode from AgentRun

    Returns:
        Intent name (meals, routines, chores, generic)
    """
    # Map various graph names to intents
    intent_map = {
        "meals": "meals",
        "meal": "meals",
        "meal_planning": "meals",
        "meal_planner": "meals",
        "routines": "routines",
        "routine": "routines",
        "bedtime": "routines",
        "bedtime_routine": "routines",
        "chores": "chores",
        "chore": "chores",
        "household": "chores",
        "generic": "generic",
        "chat": "generic",
        "general": "generic",
    }

    # Try exact match first
    if graph in intent_map:
        return intent_map[graph]

    # Try lowercase match
    graph_lower = graph.lower()
    if graph_lower in intent_map:
        return intent_map[graph_lower]

    # Try partial match
    for key in intent_map:
        if key in graph_lower or graph_lower in key:
            return intent_map[key]

    # Default to generic
    return "generic"


def get_user_usage_summary(
    db: Session,
    user_id: int,
    period_days: int = 30
) -> Dict[str, Any]:
    """
    Get usage summary for a user over a time period.

    Args:
        db: Database session
        user_id: User ID
        period_days: Number of days to look back (default 30)

    Returns:
        Dictionary with usage summary including:
        - total_requests
        - total_tokens
        - total_cost_cents
        - by_intent breakdown
        - tier information
    """
    try:
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # Query all runs for the user in the time period
        runs = db.query(AgentRun).filter(
            and_(
                AgentRun.user_id == user_id,
                AgentRun.created_at >= start_date,
                AgentRun.created_at <= end_date
            )
        ).all()

        # Initialize aggregates
        total_requests = len(runs)
        total_tokens = 0
        total_cost_cents = 0
        by_intent: Dict[str, Dict[str, Any]] = {}

        # Get first and last seen times
        first_seen = None
        last_seen = None

        # Aggregate data
        for run in runs:
            # Update totals
            total_tokens += run.total_tokens or 0
            total_cost_cents += run.cost_cents or 0

            # Track first/last seen
            if not first_seen or run.created_at < first_seen:
                first_seen = run.created_at
            if not last_seen or run.created_at > last_seen:
                last_seen = run.created_at

            # Aggregate by intent
            intent = get_intent_from_graph(run.graph)
            if intent not in by_intent:
                by_intent[intent] = {
                    "requests": 0,
                    "tokens": 0,
                    "cost_cents": 0
                }

            by_intent[intent]["requests"] += 1
            by_intent[intent]["tokens"] += run.total_tokens or 0
            by_intent[intent]["cost_cents"] += run.cost_cents or 0

        # Get tier information
        tier = get_user_tier(user_id, db)
        tier_info = USAGE_TIERS.get(tier, USAGE_TIERS[DEFAULT_TIER])

        # Calculate remaining allowances (tokens-based for users)
        remaining_requests = max(0, tier_info["max_requests"] - total_requests)
        remaining_tokens = max(0, tier_info["max_tokens"] - total_tokens)
        remaining_cost_cents = max(0, tier_info["max_cost_cents"] - total_cost_cents)  # Admin only

        # Calculate usage percentages (token-based for users, cost for admin)
        request_usage_percent = min(100, (total_requests / tier_info["max_requests"] * 100)) if tier_info["max_requests"] > 0 else 0
        token_usage_percent = min(100, (total_tokens / tier_info["max_tokens"] * 100)) if tier_info["max_tokens"] > 0 else 0
        cost_usage_percent = min(100, (total_cost_cents / tier_info["max_cost_cents"] * 100)) if tier_info["max_cost_cents"] > 0 else 0  # Admin only

        # Build response
        response = {
            "user_id": user_id,
            "period_days": period_days,
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "total_requests": total_requests,
            "total_tokens": total_tokens,
            "total_cost_cents": total_cost_cents,  # Admin only - not shown in app
            "by_intent": by_intent,
            "tier": tier,
            "tier_info": {
                "name": tier,
                "display_name": tier_info["display_name"],
                "max_requests": tier_info["max_requests"],
                "max_tokens": tier_info["max_tokens"],
                "max_cost_cents": tier_info["max_cost_cents"],  # Admin only
                "description": tier_info["description"]
            },
            "remaining_requests": remaining_requests,
            "remaining_tokens": remaining_tokens,
            "remaining_cost_cents": remaining_cost_cents,  # Admin only
            "request_usage_percent": round(request_usage_percent, 1),
            "token_usage_percent": round(token_usage_percent, 1),
            "cost_usage_percent": round(cost_usage_percent, 1),  # Admin only
            "first_seen": first_seen.isoformat() if first_seen else None,
            "last_seen": last_seen.isoformat() if last_seen else None
        }

        return response

    except Exception as e:
        logger.error(f"Error getting usage summary for user {user_id}: {e}")
        # Return empty stats on error
        default_tier = USAGE_TIERS[DEFAULT_TIER]
        return {
            "user_id": user_id,
            "period_days": period_days,
            "total_requests": 0,
            "total_tokens": 0,
            "total_cost_cents": 0,
            "by_intent": {},
            "tier": DEFAULT_TIER,
            "tier_info": {
                "name": DEFAULT_TIER,
                "display_name": default_tier["display_name"],
                "max_requests": default_tier["max_requests"],
                "max_tokens": default_tier["max_tokens"],
                "max_cost_cents": default_tier["max_cost_cents"],
                "description": default_tier["description"]
            },
            "remaining_requests": default_tier["max_requests"],
            "remaining_tokens": default_tier["max_tokens"],
            "remaining_cost_cents": default_tier["max_cost_cents"],
            "request_usage_percent": 0,
            "token_usage_percent": 0,
            "cost_usage_percent": 0,
            "first_seen": None,
            "last_seen": None,
            "error": str(e)
        }


def get_usage_trends(
    db: Session,
    user_id: int,
    period_days: int = 30,
    bucket_size_days: int = 1
) -> Dict[str, Any]:
    """
    Get usage trends over time, bucketed by day/week/month.

    Args:
        db: Database session
        user_id: User ID
        period_days: Number of days to look back
        bucket_size_days: Size of each bucket (1=daily, 7=weekly)

    Returns:
        Dictionary with time-series data
    """
    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # Query runs grouped by date
        query = db.query(
            func.date_trunc('day', AgentRun.created_at).label('date'),
            func.count(AgentRun.id).label('requests'),
            func.sum(AgentRun.total_tokens).label('tokens'),
            func.sum(AgentRun.cost_cents).label('cost_cents')
        ).filter(
            and_(
                AgentRun.user_id == user_id,
                AgentRun.created_at >= start_date,
                AgentRun.created_at <= end_date
            )
        ).group_by(
            func.date_trunc('day', AgentRun.created_at)
        ).order_by(
            func.date_trunc('day', AgentRun.created_at)
        ).all()

        # Format results
        trends = []
        for row in query:
            trends.append({
                "date": row.date.isoformat() if row.date else None,
                "requests": row.requests or 0,
                "tokens": row.tokens or 0,
                "cost_cents": row.cost_cents or 0
            })

        return {
            "user_id": user_id,
            "period_days": period_days,
            "bucket_size_days": bucket_size_days,
            "trends": trends
        }

    except Exception as e:
        logger.error(f"Error getting usage trends for user {user_id}: {e}")
        return {
            "user_id": user_id,
            "period_days": period_days,
            "bucket_size_days": bucket_size_days,
            "trends": [],
            "error": str(e)
        }


def get_all_users_usage_summary(
    db: Session,
    period_days: int = 30,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """
    Get usage summary for all users (admin function).

    Args:
        db: Database session
        period_days: Number of days to look back
        limit: Maximum number of users to return

    Returns:
        List of usage summaries sorted by total_cost_cents
    """
    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # Query aggregated data for all users
        query = db.query(
            AgentRun.user_id,
            func.count(AgentRun.id).label('total_requests'),
            func.sum(AgentRun.total_tokens).label('total_tokens'),
            func.sum(AgentRun.cost_cents).label('total_cost_cents')
        ).filter(
            and_(
                AgentRun.created_at >= start_date,
                AgentRun.created_at <= end_date
            )
        ).group_by(
            AgentRun.user_id
        ).order_by(
            func.sum(AgentRun.cost_cents).desc()
        ).limit(limit).all()

        summaries = []
        for row in query:
            summaries.append({
                "user_id": row.user_id,
                "total_requests": row.total_requests or 0,
                "total_tokens": row.total_tokens or 0,
                "total_cost_cents": row.total_cost_cents or 0,
                "tier": get_user_tier(row.user_id, db)
            })

        return summaries

    except Exception as e:
        logger.error(f"Error getting all users usage summary: {e}")
        return []
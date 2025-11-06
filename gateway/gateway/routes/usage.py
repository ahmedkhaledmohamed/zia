"""
Usage tracking API endpoints.

Provides token usage and cost statistics for users and admins.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.db.models import AgentRun, User

router = APIRouter(tags=["usage"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class UserUsageStats(BaseModel):
    user_id: int
    period_days: int
    total_runs: int
    total_tokens: int
    input_tokens: int
    output_tokens: int
    total_cost_cents: int
    total_cost_usd: float
    avg_tokens_per_run: float
    models_used: dict


class AdminStats(BaseModel):
    period_days: int
    total_users: int
    total_runs: int
    total_tokens: int
    total_cost_cents: int
    total_cost_usd: float
    top_users: list[dict]
    models_breakdown: dict


@router.get("/users/{user_id}/usage")
async def get_user_usage(
    user_id: int,
    days: int = Query(30, description="Number of days to look back"),
    db: Session = Depends(get_db)
) -> UserUsageStats:
    """
    Get usage statistics for a specific user.

    Returns token usage, cost, and model breakdown for the specified period.
    """
    # Calculate date threshold
    since = datetime.utcnow() - timedelta(days=days)

    # Query agent runs for this user
    runs = db.query(AgentRun).filter(
        AgentRun.user_id == user_id,
        AgentRun.created_at >= since
    ).all()

    if not runs:
        return UserUsageStats(
            user_id=user_id,
            period_days=days,
            total_runs=0,
            total_tokens=0,
            input_tokens=0,
            output_tokens=0,
            total_cost_cents=0,
            total_cost_usd=0.0,
            avg_tokens_per_run=0.0,
            models_used={}
        )

    # Aggregate stats
    total_runs = len(runs)
    total_tokens = sum(r.total_tokens for r in runs)
    input_tokens = sum(r.input_tokens for r in runs)
    output_tokens = sum(r.output_tokens for r in runs)
    total_cost_cents = sum(r.cost_cents for r in runs)

    # Aggregate models used
    models_used = {}
    for run in runs:
        if run.models_used:
            for model, count in run.models_used.items():
                models_used[model] = models_used.get(model, 0) + count

    return UserUsageStats(
        user_id=user_id,
        period_days=days,
        total_runs=total_runs,
        total_tokens=total_tokens,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_cost_cents=total_cost_cents,
        total_cost_usd=total_cost_cents / 100.0,
        avg_tokens_per_run=total_tokens / total_runs if total_runs > 0 else 0.0,
        models_used=models_used
    )


@router.get("/admin/stats")
async def get_admin_stats(
    days: int = Query(30, description="Number of days to look back"),
    db: Session = Depends(get_db)
) -> AdminStats:
    """
    Get platform-wide usage statistics (admin only).

    Returns aggregate stats across all users for the specified period.

    TODO: Add proper admin authentication
    """
    # Calculate date threshold
    since = datetime.utcnow() - timedelta(days=days)

    # Query all runs in period
    runs = db.query(AgentRun).filter(
        AgentRun.created_at >= since
    ).all()

    if not runs:
        return AdminStats(
            period_days=days,
            total_users=0,
            total_runs=0,
            total_tokens=0,
            total_cost_cents=0,
            total_cost_usd=0.0,
            top_users=[],
            models_breakdown={}
        )

    # Aggregate stats
    total_runs = len(runs)
    total_tokens = sum(r.total_tokens for r in runs)
    total_cost_cents = sum(r.cost_cents for r in runs)

    # Count unique users
    unique_users = len(set(r.user_id for r in runs))

    # Top users by token usage
    user_tokens = {}
    user_costs = {}
    for run in runs:
        user_tokens[run.user_id] = user_tokens.get(run.user_id, 0) + run.total_tokens
        user_costs[run.user_id] = user_costs.get(run.user_id, 0) + run.cost_cents

    top_users = [
        {
            "user_id": user_id,
            "total_tokens": tokens,
            "total_cost_cents": user_costs[user_id],
            "total_cost_usd": user_costs[user_id] / 100.0
        }
        for user_id, tokens in sorted(user_tokens.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    # Models breakdown
    models_breakdown = {}
    for run in runs:
        if run.models_used:
            for model, count in run.models_used.items():
                models_breakdown[model] = models_breakdown.get(model, 0) + count

    return AdminStats(
        period_days=days,
        total_users=unique_users,
        total_runs=total_runs,
        total_tokens=total_tokens,
        total_cost_cents=total_cost_cents,
        total_cost_usd=total_cost_cents / 100.0,
        top_users=top_users,
        models_breakdown=models_breakdown
    )

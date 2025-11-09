"""
Admin and ops endpoints for monitoring and configuration.
"""

import os
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, Any
from fastapi import APIRouter, Depends
import structlog
import redis

from gateway.admin.deps import require_admin
from gateway.experiments.config import load_experiments
from gateway.db.session import engine

logger = structlog.get_logger("admin")
router = APIRouter()


def _redis():
    """Get Redis client."""
    return redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)


@router.get("/experiments")
def experiments_admin(_: int = Depends(require_admin)) -> Dict[str, Any]:
    """
    View current experiment configuration and sampling rates.

    Returns experiment definitions and online eval sampling percentage.
    """
    exps = load_experiments()
    sampling = float(os.getenv("ONLINE_EVAL_SAMPLE_PCT", "0.0"))

    return {
        "experiments": {k: e.model_dump() for k, e in exps.items()},
        "online_eval_sample_pct": sampling,
        "variant_counts": {}  # Can extend later to tally per-variant in Redis
    }


@router.get("/healthz")
def healthz_admin(_: int = Depends(require_admin)) -> Dict[str, Any]:
    """
    Comprehensive health check for all system dependencies.

    Checks:
    - Database connectivity
    - Redis connectivity
    - Provider API keys presence
    - Response time

    Returns status: "ok" if all critical checks pass, "degraded" otherwise.
    """
    checks = {
        "db": False,
        "redis": False,
        "providers": {},
        "response_time_ms": None
    }
    t0 = time.perf_counter()

    # Database check
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        checks["db"] = True
    except Exception as e:
        checks["db_error"] = str(e)

    # Redis check
    try:
        _redis().ping()
        checks["redis"] = True
    except Exception as e:
        checks["redis_error"] = str(e)

    # Provider keys presence check
    checks["providers"] = {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "together": bool(os.getenv("TOGETHER_API_KEY")),
    }

    checks["response_time_ms"] = round((time.perf_counter() - t0) * 1000, 2)

    # Determine overall status
    status = "ok" if all([checks["db"], checks["redis"]]) else "degraded"

    return {"status": status, "checks": checks}


@router.get("/costs")
def costs_admin(days: int = 14, _: int = Depends(require_admin)) -> Dict[str, Any]:
    """
    Aggregate daily model costs from Redis.

    Args:
        days: Number of days to look back (default: 14)

    Returns:
        Daily cost series and total across the period.
    """
    r = _redis()
    today = datetime.now(timezone.utc).date()
    series = []
    total = 0.0

    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        k = f"cost:{d.isoformat()}"
        v = r.get(k)
        usd = float(v) if v is not None else 0.0
        total += usd
        series.append({"date": d.isoformat(), "usd": round(usd, 6)})

    return {
        "days": days,
        "total_usd": round(total, 4),
        "daily": series
    }

"""
Usage tracking API endpoints.

Provides token usage and cost statistics for users and admins.
Updated for Step 39: Added user usage summary with tier information.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.db.models import AgentRun, User
from gateway.auth.dependencies import get_current_user
from gateway.services.usage_summary import (
    get_user_usage_summary,
    get_usage_trends,
    get_all_users_usage_summary,
    get_user_tier,
    USAGE_TIERS,
    DEFAULT_TIER,
    is_founder_available,
    get_founder_slots_remaining,
    FOUNDER_LIMIT,
)
from gateway.usage_limits import check_weekly_quota
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/usage", tags=["usage"])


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


@router.get("/summary")
async def get_usage_summary(
    period_days: int = Query(default=30, ge=1, le=365, description="Number of days to look back"),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get usage summary for the authenticated user (Step 39).

    Returns:
        - total_requests: Total API requests in period
        - total_tokens: Total tokens consumed
        - total_cost_cents: Total estimated cost in cents
        - by_intent: Breakdown by intent (meals, routines, chores, generic)
        - tier: User's current tier (informational)
        - tier_info: Tier details including limits
        - remaining_requests: Requests remaining in tier
        - remaining_cost_cents: Budget remaining in tier
        - request_usage_percent: Percentage of tier requests used
        - cost_usage_percent: Percentage of tier budget used
        - first_seen: First activity in period
        - last_seen: Most recent activity in period
    """
    try:
        logger.info(f"Getting usage summary for user {user_id}, period={period_days} days")

        summary = get_user_usage_summary(
            db=db,
            user_id=user_id,
            period_days=period_days
        )

        return summary

    except Exception as e:
        logger.error(f"Error getting usage summary for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve usage summary")


@router.get("/trends")
async def get_usage_trends_endpoint(
    period_days: int = Query(default=30, ge=1, le=365, description="Number of days to look back"),
    bucket_size_days: int = Query(default=1, ge=1, le=30, description="Bucket size in days (1=daily, 7=weekly)"),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get usage trends over time for the authenticated user (Step 39).

    Returns time-series data bucketed by day/week showing requests, tokens, and costs.
    """
    try:
        logger.info(f"Getting usage trends for user {user_id}, period={period_days} days, bucket={bucket_size_days}")

        trends = get_usage_trends(
            db=db,
            user_id=user_id,
            period_days=period_days,
            bucket_size_days=bucket_size_days
        )

        return trends

    except Exception as e:
        logger.error(f"Error getting usage trends for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve usage trends")


@router.get("/tier")
async def get_tier_info(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get tier information for the authenticated user.

    Returns:
    - tier: "free" | "premium" | "founder"
    - is_premium: boolean
    - limits: weekly quotas per action type
    - usage: current week's usage counts
    - resets_at: next Monday 00:00 UTC
    - available_tiers: all tier definitions
    """
    try:
        current_tier = get_user_tier(user_id, db)
        tier_data = USAGE_TIERS.get(current_tier, USAGE_TIERS[DEFAULT_TIER])
        is_premium = current_tier in ("premium", "founder")

        # Build current tier info with name field for iOS compatibility
        current_tier_info = {
            "name": current_tier,
            **tier_data
        }

        # Build available tiers with name field in each
        available_tiers = {
            tier_name: {"name": tier_name, **tier_info}
            for tier_name, tier_info in USAGE_TIERS.items()
        }

        # Get weekly quota status for each action type
        weekly_quotas = {}
        for action in ("ai_plans", "chat_messages", "saved_artifacts"):
            quota = check_weekly_quota(db, user_id, action)
            weekly_quotas[action] = {
                "limit": quota["limit"],
                "used": quota["used"],
                "remaining": quota["remaining"],
                "allowed": quota["allowed"],
            }

        return {
            "tier": current_tier,
            "is_premium": is_premium,
            "current_tier": current_tier,
            "current_tier_info": current_tier_info,
            "limits": tier_data.get("weekly_limits", {}),
            "usage": weekly_quotas,
            "resets_at": check_weekly_quota(db, user_id, "ai_plans")["resets_at"],
            "available_tiers": available_tiers,
            "note": ""
        }

    except Exception as e:
        logger.error(f"Error getting tier info for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve tier information")


@router.get("/founder-status")
async def get_founder_status():
    """
    Get founder tier availability (M2.4).

    No auth required — used by paywall UI and marketing pages.

    Returns:
        available: Whether founder slots are still open
        slots_remaining: How many spots are left
        total_slots: Total founder slots (default 100)
    """
    return {
        "available": is_founder_available(),
        "slots_remaining": get_founder_slots_remaining(),
        "total_slots": FOUNDER_LIMIT,
    }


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


@router.get("/admin/dashboard")
async def admin_dashboard():
    """
    Web-based admin dashboard for monitoring platform usage.

    Shows key metrics, costs, top users, and trends in a simple HTML interface.
    """
    from fastapi.responses import HTMLResponse

    html = """
<!DOCTYPE html>
<html>
<head>
    <title>Parenting Assistant - Admin Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f7;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { font-size: 32px; font-weight: 600; margin-bottom: 10px; color: #1d1d1f; }
        .subtitle { color: #86868b; margin-bottom: 30px; }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric-card {
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }
        .metric-label { font-size: 13px; color: #86868b; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px; }
        .metric-value { font-size: 36px; font-weight: 600; color: #1d1d1f; }
        .metric-subtext { font-size: 14px; color: #86868b; margin-top: 8px; }
        .section {
            background: white;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }
        .section-title { font-size: 20px; font-weight: 600; margin-bottom: 16px; color: #1d1d1f; }
        table { width: 100%; border-collapse: collapse; }
        th { text-align: left; padding: 12px; background: #f5f5f7; font-weight: 600; color: #1d1d1f; font-size: 13px; }
        td { padding: 12px; border-bottom: 1px solid #f5f5f7; }
        .refresh-btn {
            background: #0071e3;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            margin-bottom: 20px;
        }
        .refresh-btn:hover { background: #0077ed; }
        .status-healthy { color: #34c759; }
        .status-warning { color: #ff9500; }
        .status-error { color: #ff3b30; }
        .period-selector {
            display: inline-block;
            margin-left: 16px;
            padding: 8px 16px;
            background: #f5f5f7;
            border-radius: 8px;
            font-size: 14px;
        }
        .period-selector select {
            border: none;
            background: transparent;
            font-size: 14px;
            font-weight: 600;
            color: #1d1d1f;
            cursor: pointer;
        }
        .health-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-top: 16px;
        }
        .health-item {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 12px;
            background: #f5f5f7;
            border-radius: 8px;
        }
        .health-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            flex-shrink: 0;
        }
        .health-dot.ok { background: #34c759; }
        .health-dot.error { background: #ff3b30; }
        .cost-table { font-size: 13px; }
        .cost-table td { padding: 8px 12px; }
        .badge {
            display: inline-block;
            padding: 4px 8px;
            background: #f5f5f7;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 600;
            color: #1d1d1f;
        }
        .badge.active { background: #34c759; color: white; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Admin Dashboard</h1>
        <p class="subtitle">Platform usage and cost monitoring</p>

        <button class="refresh-btn" onclick="loadAll()">Refresh Data</button>
        <div class="period-selector">
            <label>Period:</label>
            <select id="periodSelect" onchange="loadStats()">
                <option value="7">Last 7 days</option>
                <option value="30" selected>Last 30 days</option>
                <option value="90">Last 90 days</option>
            </select>
        </div>

        <div class="metrics-grid" id="metricsGrid">
            <div class="metric-card">
                <div class="metric-label">Total Users</div>
                <div class="metric-value" id="totalUsers">-</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Total Requests</div>
                <div class="metric-value" id="totalRuns">-</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Total Tokens</div>
                <div class="metric-value" id="totalTokens">-</div>
                <div class="metric-subtext" id="avgTokens"></div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Total Cost</div>
                <div class="metric-value" id="totalCost">-</div>
                <div class="metric-subtext" id="avgCost"></div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">System Health</h2>
            <div class="health-grid">
                <div class="health-item">
                    <div class="health-dot" id="healthDb"></div>
                    <span>Database</span>
                </div>
                <div class="health-item">
                    <div class="health-dot" id="healthRedis"></div>
                    <span>Redis</span>
                </div>
                <div class="health-item">
                    <div class="health-dot" id="healthOpenAI"></div>
                    <span>OpenAI</span>
                </div>
                <div class="health-item">
                    <div class="health-dot" id="healthAnthropic"></div>
                    <span>Anthropic</span>
                </div>
            </div>
            <p style="margin-top:12px;font-size:13px;color:#86868b;">
                Overall: <span id="healthStatus" class="status-healthy">●</span>
                <span id="healthStatusText">Healthy</span>
                <span style="margin-left:16px;">Response time: <strong id="healthResponseTime">-</strong></span>
            </p>
        </div>

        <div class="section">
            <h2 class="section-title">Experiments & Config</h2>
            <p style="font-size:14px;color:#1d1d1f;margin-bottom:8px;">
                <strong>Online Eval Sampling:</strong> <span id="evalSamplePct">-</span>%
            </p>
            <p style="font-size:14px;color:#1d1d1f;">
                <strong>Active Experiments:</strong> <span id="activeExperiments">-</span>
            </p>
        </div>

        <div class="section">
            <h2 class="section-title">Daily Costs (Last 14 Days)</h2>
            <table class="cost-table">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Cost (USD)</th>
                    </tr>
                </thead>
                <tbody id="dailyCostsTable">
                    <tr><td colspan="2" style="text-align:center;color:#86868b;">Loading...</td></tr>
                </tbody>
            </table>
            <p style="margin-top:12px;font-size:14px;color:#1d1d1f;">
                <strong>14-Day Total:</strong> $<span id="dailyCostsTotal">-</span>
            </p>
        </div>

        <div class="section">
            <h2 class="section-title">Subscription Metrics</h2>
            <div class="metrics-grid" id="revenueGrid">
                <div class="metric-card">
                    <div class="metric-label">Total Subscribers</div>
                    <div class="metric-value" id="totalSubscribers">-</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Free Users</div>
                    <div class="metric-value" id="freeUsers">-</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Plus Users</div>
                    <div class="metric-value" id="plusUsers">-</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Pro Users</div>
                    <div class="metric-value" id="proUsers">-</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Founder Users</div>
                    <div class="metric-value" id="founderUsers">-</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Conversion Rate</div>
                    <div class="metric-value" id="conversionRate">-</div>
                </div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">Top Users by Usage</h2>
            <table>
                <thead>
                    <tr>
                        <th>User ID</th>
                        <th>Total Tokens</th>
                        <th>Cost</th>
                    </tr>
                </thead>
                <tbody id="topUsersTable">
                    <tr><td colspan="3" style="text-align:center;color:#86868b;">Loading...</td></tr>
                </tbody>
            </table>
        </div>

        <div class="section">
            <h2 class="section-title">Model Usage Breakdown</h2>
            <table>
                <thead>
                    <tr>
                        <th>Model</th>
                        <th>Calls</th>
                    </tr>
                </thead>
                <tbody id="modelsTable">
                    <tr><td colspan="2" style="text-align:center;color:#86868b;">Loading...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <script>
        async function loadStats() {
            const days = document.getElementById('periodSelect').value;
            const response = await fetch(`/v1/usage/admin/stats?days=${days}`);
            const data = await response.json();

            // Update metrics
            document.getElementById('totalUsers').textContent = data.total_users.toLocaleString();
            document.getElementById('totalRuns').textContent = data.total_runs.toLocaleString();
            document.getElementById('totalTokens').textContent = data.total_tokens.toLocaleString();
            document.getElementById('totalCost').textContent = '$' + data.total_cost_usd.toFixed(2);

            const avgTokens = data.total_runs > 0 ? (data.total_tokens / data.total_runs).toFixed(0) : 0;
            const avgCost = data.total_runs > 0 ? (data.total_cost_usd / data.total_runs).toFixed(4) : 0;
            document.getElementById('avgTokens').textContent = `~${avgTokens} tokens/request`;
            document.getElementById('avgCost').textContent = `~$${avgCost}/request`;

            // Update top users table
            const topUsersHtml = data.top_users.map(u => `
                <tr>
                    <td>User ${u.user_id}</td>
                    <td>${u.total_tokens.toLocaleString()}</td>
                    <td>$${u.total_cost_usd.toFixed(2)}</td>
                </tr>
            `).join('');
            document.getElementById('topUsersTable').innerHTML = topUsersHtml || '<tr><td colspan="3" style="text-align:center;color:#86868b;">No data</td></tr>';

            // Update models table
            const modelsHtml = Object.entries(data.models_breakdown).map(([model, count]) => `
                <tr>
                    <td>${model}</td>
                    <td>${count.toLocaleString()}</td>
                </tr>
            `).join('');
            document.getElementById('modelsTable').innerHTML = modelsHtml || '<tr><td colspan="2" style="text-align:center;color:#86868b;">No data</td></tr>';
        }

        async function loadHealth() {
            try {
                const response = await fetch('/v1/usage/admin/dashboard/health');
                const data = await response.json();

                // Update health indicators
                document.getElementById('healthDb').className = 'health-dot ' + (data.checks.db ? 'ok' : 'error');
                document.getElementById('healthRedis').className = 'health-dot ' + (data.checks.redis ? 'ok' : 'error');
                document.getElementById('healthOpenAI').className = 'health-dot ' + (data.checks.providers.openai ? 'ok' : 'error');
                document.getElementById('healthAnthropic').className = 'health-dot ' + (data.checks.providers.anthropic ? 'ok' : 'error');

                // Update overall status
                const isHealthy = data.status === 'ok';
                const statusEl = document.getElementById('healthStatus');
                statusEl.className = isHealthy ? 'status-healthy' : 'status-error';
                document.getElementById('healthStatusText').textContent = isHealthy ? 'Healthy' : 'Degraded';
                document.getElementById('healthResponseTime').textContent = data.checks.response_time_ms.toFixed(1) + 'ms';
            } catch (err) {
                console.error('Failed to load health:', err);
            }
        }

        async function loadExperiments() {
            try {
                const response = await fetch('/v1/usage/admin/dashboard/experiments');
                const data = await response.json();

                document.getElementById('evalSamplePct').textContent = (data.online_eval_sample_pct * 100).toFixed(1);
                const experimentCount = Object.keys(data.experiments || {}).length;
                document.getElementById('activeExperiments').textContent = experimentCount;
            } catch (err) {
                console.error('Failed to load experiments:', err);
            }
        }

        async function loadDailyCosts() {
            try {
                const response = await fetch('/v1/usage/admin/dashboard/costs?days=14');
                const data = await response.json();

                // Update table
                const costsHtml = data.daily.map(d => `
                    <tr>
                        <td>${d.date}</td>
                        <td>$${d.usd.toFixed(4)}</td>
                    </tr>
                `).join('');
                document.getElementById('dailyCostsTable').innerHTML = costsHtml || '<tr><td colspan="2" style="text-align:center;color:#86868b;">No data</td></tr>';

                // Update total
                document.getElementById('dailyCostsTotal').textContent = data.total_usd.toFixed(4);
            } catch (err) {
                console.error('Failed to load daily costs:', err);
            }
        }

        async function loadRevenue() {
            try {
                const response = await fetch('/v1/usage/admin/dashboard/revenue');
                const data = await response.json();

                document.getElementById('totalSubscribers').textContent = data.total_paid;
                document.getElementById('freeUsers').textContent = data.by_tier.free || 0;
                document.getElementById('plusUsers').textContent = data.by_tier.plus || 0;
                document.getElementById('proUsers').textContent = data.by_tier.pro || 0;
                document.getElementById('founderUsers').textContent = data.by_tier.founder || 0;
                document.getElementById('conversionRate').textContent = data.conversion_rate + '%';
            } catch (err) {
                console.error('Failed to load revenue:', err);
            }
        }

        async function loadAll() {
            await Promise.all([
                loadStats(),
                loadHealth(),
                loadExperiments(),
                loadDailyCosts(),
                loadRevenue()
            ]);
        }

        // Load all data on page load
        loadAll();
    </script>
</body>
</html>
    """

    return HTMLResponse(content=html)


@router.get("/admin/dashboard/health")
async def dashboard_health():
    """Dashboard-specific health check endpoint (no auth required)."""
    import os
    import time
    import redis
    from gateway.db.session import engine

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
    except Exception:
        pass

    # Redis check
    try:
        r = redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)
        r.ping()
        checks["redis"] = True
    except Exception:
        pass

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


@router.get("/admin/dashboard/experiments")
async def dashboard_experiments():
    """Dashboard-specific experiments endpoint (no auth required)."""
    import os
    from gateway.experiments.config import load_experiments

    exps = load_experiments()
    sampling = float(os.getenv("ONLINE_EVAL_SAMPLE_PCT", "0.0"))

    return {
        "experiments": {k: e.model_dump() for k, e in exps.items()},
        "online_eval_sample_pct": sampling,
        "variant_counts": {}
    }


@router.get("/admin/dashboard/revenue")
async def dashboard_revenue(db: Session = Depends(get_db)):
    """Subscription metrics for admin dashboard (no auth required)."""
    from sqlalchemy import text

    # Count users by tier from user_profiles preferences
    tier_counts = {"free": 0, "plus": 0, "pro": 0, "founder": 0}
    total_users = 0

    try:
        # Get tier distribution from user_profiles
        result = db.execute(text("""
            SELECT
                COALESCE(preferences->>'tier', 'free') as tier,
                COUNT(*) as cnt
            FROM user_profiles
            GROUP BY COALESCE(preferences->>'tier', 'free')
        """))
        for row in result:
            tier_name = row[0]
            count = row[1]
            # Normalize "premium" to "pro"
            if tier_name == "premium":
                tier_name = "pro"
            if tier_name in tier_counts:
                tier_counts[tier_name] += count
            else:
                tier_counts["free"] += count
            total_users += count
    except Exception:
        # If user_profiles table doesn't exist, fall back to User count
        user_count = db.query(func.count(User.id)).scalar() or 0
        tier_counts["free"] = user_count
        total_users = user_count

    total_paid = tier_counts["plus"] + tier_counts["pro"] + tier_counts["founder"]
    conversion_rate = round((total_paid / total_users * 100), 1) if total_users > 0 else 0.0

    return {
        "total_users": total_users,
        "total_paid": total_paid,
        "by_tier": tier_counts,
        "conversion_rate": conversion_rate,
    }


@router.get("/admin/dashboard/costs")
async def dashboard_costs(days: int = Query(14, description="Number of days to look back")):
    """Dashboard-specific costs endpoint (no auth required)."""
    import os
    import redis
    from datetime import datetime, timedelta, timezone

    r = redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)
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

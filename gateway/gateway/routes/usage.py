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
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Admin Dashboard</h1>
        <p class="subtitle">Platform usage and cost monitoring</p>

        <button class="refresh-btn" onclick="loadStats()">Refresh Data</button>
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
            const response = await fetch(`/v1/admin/stats?days=${days}`);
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

        // Load stats on page load
        loadStats();
    </script>
</body>
</html>
    """

    return HTMLResponse(content=html)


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

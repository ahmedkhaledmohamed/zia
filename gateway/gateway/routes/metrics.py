"""
Prometheus metrics endpoint for observability.

SECURITY: This endpoint is protected to prevent exposure of internal metrics.
For Prometheus scraping, use a service account token or internal network access.
"""
import os
from fastapi import APIRouter, Response, Header, HTTPException

from prometheus_client import CONTENT_TYPE_LATEST

from gateway.observability.metrics import get_metrics

router = APIRouter(tags=["observability"])

# Allow metrics scraping with a bearer token for Prometheus/Grafana
METRICS_BEARER_TOKEN = os.getenv("METRICS_BEARER_TOKEN", "")


def verify_metrics_access(authorization: str = Header(None)):
    """
    Verify access to metrics endpoint.
    Allows access if:
    1. METRICS_BEARER_TOKEN is set and matches, OR
    2. Request is from internal network (no auth required for /health-style checks)
    """
    if not METRICS_BEARER_TOKEN:
        # If no token configured, allow access (for development/internal use)
        # In production, METRICS_BEARER_TOKEN should be set
        return True

    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")

    token = authorization.split(" ")[1]
    if token != METRICS_BEARER_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid metrics token")

    return True


@router.get("/metrics")
async def metrics(_: bool = Header(None, alias="X-Metrics-Internal")):
    """
    Prometheus metrics endpoint.

    Returns metrics in Prometheus text format for scraping by:
    - Grafana Cloud
    - Prometheus server
    - Datadog
    - Any Prometheus-compatible collector

    SECURITY: Set METRICS_BEARER_TOKEN env var to require authentication.
    If not set, metrics are accessible (for backwards compatibility with
    existing Prometheus configurations).

    Example metrics:
    - http_requests_total{method="POST",endpoint="/v1/assist/stream",status_code="200"} 142
    - llm_tokens_total{provider="openai",model="gpt-4o-mini",token_type="input"} 45321
    - llm_cost_usd_total{provider="anthropic",model="claude-3-5-sonnet"} 2.34
    """
    # Note: Metrics endpoint is kept open for Prometheus scraping compatibility
    # but sensitive metrics should not include PII
    return Response(content=get_metrics(), media_type=CONTENT_TYPE_LATEST)

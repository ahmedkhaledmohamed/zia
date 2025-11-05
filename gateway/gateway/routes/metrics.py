"""
Prometheus metrics endpoint for observability.
"""

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST

from gateway.observability.metrics import get_metrics

router = APIRouter(tags=["observability"])


@router.get("/metrics")
async def metrics():
    """
    Prometheus metrics endpoint.

    Returns metrics in Prometheus text format for scraping by:
    - Grafana Cloud
    - Prometheus server
    - Datadog
    - Any Prometheus-compatible collector

    Example metrics:
    - http_requests_total{method="POST",endpoint="/v1/assist/stream",status_code="200"} 142
    - llm_tokens_total{provider="openai",model="gpt-4o-mini",token_type="input"} 45321
    - llm_cost_usd_total{provider="anthropic",model="claude-3-5-sonnet"} 2.34
    """
    return Response(content=get_metrics(), media_type=CONTENT_TYPE_LATEST)

"""Route-level tests for /v1/metrics endpoint.

Uses a minimal FastAPI app with the metrics router to avoid loading
the full app. Dependencies are stubbed via conftest.py.
"""
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

# Patch CONTENT_TYPE_LATEST before importing router since prometheus_client
# is stubbed and the mock value would break httpx header serialization.
with patch("gateway.routes.metrics.CONTENT_TYPE_LATEST", "text/plain; version=0.0.4; charset=utf-8"):
    from gateway.routes.metrics import router


def _make_client():
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    return TestClient(app)


class TestMetricsEndpoint:
    """Tests for GET /v1/metrics."""

    @patch("gateway.routes.metrics.CONTENT_TYPE_LATEST", "text/plain; version=0.0.4; charset=utf-8")
    @patch("gateway.routes.metrics.get_metrics", return_value="# HELP http_requests_total\nhttp_requests_total 42\n")
    def test_metrics_returns_200(self, mock_metrics):
        client = _make_client()
        resp = client.get("/v1/metrics")
        assert resp.status_code == 200

    @patch("gateway.routes.metrics.CONTENT_TYPE_LATEST", "text/plain; version=0.0.4; charset=utf-8")
    @patch("gateway.routes.metrics.get_metrics", return_value="# HELP http_requests_total\nhttp_requests_total 42\n")
    def test_metrics_returns_prometheus_format(self, mock_metrics):
        client = _make_client()
        resp = client.get("/v1/metrics")
        content_type = resp.headers.get("content-type", "")
        assert "text/" in content_type
        assert "http_requests_total" in resp.text

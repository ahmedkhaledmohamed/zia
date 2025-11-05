"""
Structured logging configuration using structlog.

Produces JSON-formatted logs suitable for:
- Logtail / Better Stack
- Datadog
- CloudWatch
- Any JSON log aggregator
"""

import logging
import sys
import structlog


def configure_logging():
    """
    Configure structured logging with JSON output.

    Logs will be formatted as:
    {"event": "request_complete", "path": "/v1/assist/stream", "status": 200, "duration_ms": 1234, "timestamp": "2025-01-05T10:30:00Z"}
    """
    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str = None):
    """Get a structured logger instance."""
    return structlog.get_logger(name)

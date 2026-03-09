"""PostHog analytics service.

Wraps PostHog Python SDK for product analytics tracking.
Gracefully no-ops if POSTHOG_API_KEY is not set (local dev).
"""
from __future__ import annotations

import os
import logging

logger = logging.getLogger(__name__)

_posthog = None


def init():
    """Initialize PostHog client. Call once on app startup."""
    global _posthog
    api_key = os.getenv("POSTHOG_API_KEY")
    host = os.getenv("POSTHOG_HOST", "https://us.i.posthog.com")

    if not api_key:
        logger.info("POSTHOG_API_KEY not set — analytics disabled")
        return

    import posthog
    posthog.project_api_key = api_key
    posthog.host = host
    _posthog = posthog
    logger.info("PostHog analytics initialized")


def capture(user_id: int, event: str, properties: dict | None = None):
    """Track an event for a user."""
    if _posthog is None:
        return
    try:
        _posthog.capture(
            distinct_id=str(user_id),
            event=event,
            properties=properties or {},
        )
    except Exception as e:
        logger.warning(f"PostHog capture failed: {e}")


def identify(user_id: int, properties: dict | None = None):
    """Set or update user properties."""
    if _posthog is None:
        return
    try:
        _posthog.identify(
            distinct_id=str(user_id),
            properties=properties or {},
        )
    except Exception as e:
        logger.warning(f"PostHog identify failed: {e}")


def shutdown():
    """Flush pending events. Call on app shutdown."""
    if _posthog is None:
        return
    try:
        _posthog.shutdown()
        logger.info("PostHog shutdown complete")
    except Exception as e:
        logger.warning(f"PostHog shutdown failed: {e}")

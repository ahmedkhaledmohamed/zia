import os
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
import redis.asyncio as redis

from .routes import health, assist, users, households, feedback, auth, metrics, rag, usage, memory, artifacts, briefing, routine_runs, grocery_sessions, grocery_delivery, conversations, suggestions, push, pages, account, data_export, weekly_review, webhooks, subscription, household_sharing, well_known, app_info, knowledge, calendar, magic_link, vision, referral
from .admin import router as admin_router
from .observability.otel import setup_tracing
from .observability.logging import configure_logging, get_logger
from .services import analytics
from .observability.metrics import (
    http_requests_total,
    http_request_duration_seconds,
    active_connections,
)

# Configure structured logging
configure_logging()
logger = get_logger(__name__)

# Setup OpenTelemetry tracing
setup_tracing()

# --- Sentry Error Tracking (M0.2) ---
_sentry_dsn = os.getenv("SENTRY_DSN")
if _sentry_dsn:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    def _before_send(event, hint):
        """Strip sensitive data from Sentry events."""
        if "request" in event and "headers" in event["request"]:
            headers = event["request"]["headers"]
            if isinstance(headers, dict):
                headers.pop("authorization", None)
                headers.pop("Authorization", None)
            elif isinstance(headers, list):
                event["request"]["headers"] = [
                    h for h in headers if h[0].lower() != "authorization"
                ]
        return event

    sentry_sdk.init(
        dsn=_sentry_dsn,
        environment=os.getenv("SENTRY_ENVIRONMENT", "development"),
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
        release="0.6.0",
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
        before_send=_before_send,
    )
    logger.info("sentry_initialized", environment=os.getenv("SENTRY_ENVIRONMENT", "development"))
else:
    logger.info("sentry_skipped", reason="SENTRY_DSN not set")

app = FastAPI(title="Parenting Assistant API", version="0.6.0")

# CORS configuration (Step 8)
# SECURITY: Default to empty list (no CORS) if ALLOWED_ORIGINS not set
# In production, set ALLOWED_ORIGINS explicitly (e.g., "https://your-app.com")
_raw_origins = os.getenv("ALLOWED_ORIGINS", "")
if _raw_origins:
    origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]
else:
    # Development fallback - log warning
    origins = ["*"]  # Allow all for local development
    import logging
    logging.warning(
        "SECURITY WARNING: ALLOWED_ORIGINS not set. Using '*' for development. "
        "Set ALLOWED_ORIGINS in production!"
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging and metrics middleware
@app.middleware("http")
async def log_requests_and_metrics(request: Request, call_next):
    start_time = time.perf_counter()
    active_connections.inc()

    try:
        response = await call_next(request)

        # Track metrics
        duration = time.perf_counter() - start_time
        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code
        ).inc()
        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)

        # Structured logging
        logger.info(
            "request_complete",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
            user_agent=request.headers.get("user-agent", "unknown"),
        )

        return response
    finally:
        active_connections.dec()


# Security headers middleware (Step 8)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response

# Rate limiting will be applied via route dependencies

# Initialize rate limiter on startup
@app.on_event("startup")
async def startup_event():
    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    r = await redis.from_url(redis_url, decode_responses=True)
    await FastAPILimiter.init(r)
    analytics.init()


@app.on_event("shutdown")
async def shutdown_event():
    analytics.shutdown()

# Register routers
app.include_router(health.router, prefix="/v1")
app.include_router(metrics.router, prefix="/v1")  # Step 11: Observability
app.include_router(auth.router, prefix="/v1")  # Step 8: Apple Sign In
app.include_router(users.router, prefix="/v1")
app.include_router(households.router, prefix="/v1")
app.include_router(assist.router, prefix="/v1")
app.include_router(feedback.router, prefix="/v1")
app.include_router(rag.router, prefix="/v1")  # Step 12: RAG endpoints
app.include_router(usage.router, prefix="/v1")  # Step 14: Usage tracking
app.include_router(memory.router, prefix="/v1/memory")  # Step 17: Personalization & Memory
app.include_router(artifacts.router, prefix="/v1")  # Step 25: AI artifacts
app.include_router(briefing.router, prefix="/v1")  # Daily briefing agent
app.include_router(routine_runs.router, prefix="/v1")  # Step 42: Routine run tracking
app.include_router(grocery_sessions.router, prefix="/v1")  # Step 43: Grocery checklist
app.include_router(conversations.router, prefix="/v1")  # Multi-turn conversation memory
app.include_router(suggestions.router, prefix="/v1")  # Step 45: Proactive suggestions
app.include_router(push.router, prefix="/v1")  # Push notifications
app.include_router(account.router, prefix="/v1")  # Account management (deletion for App Store 5.1.1)
app.include_router(data_export.router, prefix="/v1")  # M7.5: GDPR data export
app.include_router(weekly_review.router, prefix="/v1")  # Step 4: Weekly family review
app.include_router(webhooks.router, prefix="/v1")  # M2.1: RevenueCat subscription webhooks
app.include_router(subscription.router, prefix="/v1")  # M2.2: Paywall config + quota checks
app.include_router(household_sharing.router, prefix="/v1")  # M3.2: Family sharing
app.include_router(admin_router.router, prefix="/v1/admin")  # Step 15: Admin & ops
app.include_router(well_known.router)  # M3.4: Apple App Site Association (no prefix)
app.include_router(app_info.router, prefix="/v1")  # M3.4: Public app info for landing page
app.include_router(knowledge.router, prefix="/v1")  # M4.1: Family knowledge graph
app.include_router(calendar.router, prefix="/v1")  # M4.3: Calendar sync for cross-domain intelligence
app.include_router(magic_link.router, prefix="/v1")  # M5.2: Magic link auth for web dashboard
app.include_router(grocery_delivery.router, prefix="/v1")  # M5.4: Grocery delivery integration (Instacart)
app.include_router(vision.router, prefix="/v1")  # M8.3: Image analysis (vision LLM)
app.include_router(referral.router, prefix="/v1")  # M9.3: Referral program
app.include_router(pages.router)  # App Store pages (support, privacy) - no prefix

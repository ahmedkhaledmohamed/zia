import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
import redis.asyncio as redis

from .routes import health, assist, users, households, feedback, auth
from .observability.otel import setup_tracing

setup_tracing()

app = FastAPI(title="Parenting Assistant API", version="0.6.0")

# CORS configuration (Step 8)
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware (Step 8)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response

# Rate limiting middleware (Step 8)
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # Skip rate limiting for health endpoint
    if request.url.path == "/v1/health":
        return await call_next(request)

    try:
        limit = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
        limiter = RateLimiter(times=limit, seconds=60)
        await limiter(request)
    except Exception:
        return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)

    return await call_next(request)

# Initialize rate limiter on startup
@app.on_event("startup")
async def startup_event():
    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    r = await redis.from_url(redis_url, decode_responses=True)
    await FastAPILimiter.init(r)

# Register routers
app.include_router(health.router, prefix="/v1")
app.include_router(auth.router, prefix="/v1")  # New: Step 8
app.include_router(users.router, prefix="/v1")
app.include_router(households.router, prefix="/v1")
app.include_router(assist.router, prefix="/v1")
app.include_router(feedback.router, prefix="/v1")

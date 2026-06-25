import os

_is_serverless = os.getenv("VERCEL") == "1"

if _is_serverless:
    # fastapi-limiter is incompatible with Vercel's vendored FastAPI/Starlette
    # (_IncludedRouter missing .path attribute). Vercel provides edge-level
    # DDoS protection, so app-level rate limiting is not needed.
    async def _noop_limiter():
        pass
    rate_limiter = _noop_limiter
else:
    from fastapi_limiter.depends import RateLimiter
    RATE_LIMIT_TIMES = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
    RATE_LIMIT_SECONDS = 60
    rate_limiter = RateLimiter(times=RATE_LIMIT_TIMES, seconds=RATE_LIMIT_SECONDS)

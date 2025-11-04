import os
from fastapi_limiter.depends import RateLimiter

# Rate limit: 30 requests per minute (default)
RATE_LIMIT_TIMES = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
RATE_LIMIT_SECONDS = 60

# Create rate limiter dependency
rate_limiter = RateLimiter(times=RATE_LIMIT_TIMES, seconds=RATE_LIMIT_SECONDS)

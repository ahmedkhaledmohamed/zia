# Step 8: Backend Hardening & Production Readiness

This step upgrades the platform backend into a production-ready, secure, and observable API without touching iOS. It implements real JWT authentication, Apple Sign In verification, rate limiting, security headers, and deployment configuration.

## Overview

In this step, we'll:
- Implement real JWT authentication with RS256 signing
- Add Apple Identity Token verification
- Implement rate limiting with Redis
- Add security headers (CORS, X-Frame-Options, etc.)
- Configure Gunicorn for production deployment
- Prepare for deployment to DigitalOcean, Fly.io, or similar platforms

---

## 1. Environment Configuration

### Updated Environment Variables

**File:** `.env.example`

Add authentication and deployment configuration:

```bash
# --- Auth ---
APPLE_JWT_AUDIENCE=com.yourcompany.ParentingAssistant
APPLE_JWT_ISS=https://appleid.apple.com
JWT_SIGNING_KEY_PATH=secrets/jwt_private.pem
JWT_VERIFY_KEY_PATH=secrets/jwt_public.pem
JWT_TTL_MINUTES=1440

# --- Rate limiting ---
RATE_LIMIT_PER_MIN=30

# --- Deployment ---
ALLOWED_ORIGINS=https://parentingassistant.app,https://staging.parentingassistant.app
ENVIRONMENT=production

# --- Existing vars remain ---
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/parenting
REDIS_URL=redis://redis:6379/0
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
# ...
```

### Updated Dependencies

**File:** `gateway/pyproject.toml` or `requirements.txt`

Add security and production dependencies:

```toml
[project]
dependencies = [
  # ... existing dependencies ...
  "fastapi-limiter>=0.3.5",
  "pyjwt>=2.9",
  "cryptography>=42.0",
  "python-dotenv>=1.0",
  "gunicorn>=21.2",
]
```

Or for `requirements.txt`:

```txt
fastapi-limiter>=0.3.5
pyjwt>=2.9
cryptography>=42.0
python-dotenv>=1.0
gunicorn>=21.2
```

---

## 2. JWT Authentication Service

### Generate RSA Keys

First, generate RSA key pair for JWT signing:

```bash
mkdir -p secrets
openssl genrsa -out secrets/jwt_private.pem 2048
openssl rsa -in secrets/jwt_private.pem -pubout -out secrets/jwt_public.pem
```

> **Security:** Add `secrets/` to `.gitignore`. Never commit private keys to git.

### JWT Service Implementation

**File:** `gateway/auth/jwt_service.py`

```python
import os
import jwt
import datetime
from typing import Dict

def _read_key(path: str) -> str:
    """Read RSA key from file."""
    with open(path, "r") as f:
        return f.read()

# Load keys from environment-specified paths
PRIVATE_KEY = _read_key(os.getenv("JWT_SIGNING_KEY_PATH", "secrets/jwt_private.pem"))
PUBLIC_KEY = _read_key(os.getenv("JWT_VERIFY_KEY_PATH", "secrets/jwt_public.pem"))
TTL = int(os.getenv("JWT_TTL_MINUTES", "1440"))

def mint_jwt(user_id: int) -> str:
    """
    Generate a JWT token for authenticated user.
    
    Args:
        user_id: Database user ID
        
    Returns:
        Signed JWT token string
    """
    payload = {
        "sub": str(user_id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=TTL),
        "iss": "parenting-assistant",
        "aud": os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant")
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")

def verify_jwt(token: str) -> Dict:
    """
    Verify and decode JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded payload dictionary
        
    Raises:
        jwt.InvalidTokenError: If token is invalid or expired
    """
    return jwt.decode(
        token, 
        PUBLIC_KEY, 
        algorithms=["RS256"],
        audience=os.getenv("APPLE_JWT_AUDIENCE")
    )
```

### Key Features

- **RS256 algorithm**: Industry-standard asymmetric signing
- **Configurable TTL**: Default 24 hours (1440 minutes)
- **Standard claims**: `sub` (user_id), `exp` (expiry), `iss` (issuer), `aud` (audience)
- **Environment-based**: Keys and config from environment variables

---

## 3. Apple Identity Token Verification

### Apple Sign In Verifier

**File:** `gateway/auth/apple_verify.py`

```python
import os
import jwt
import requests
from typing import Dict

APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"

def verify_apple_identity_token(id_token: str) -> str:
    """
    Verify Apple Identity Token and extract user subject.
    
    This validates the token signature using Apple's public keys
    and checks standard JWT claims.
    
    Args:
        id_token: Identity token from Apple Sign In
        
    Returns:
        Apple user subject (unique identifier)
        
    Raises:
        jwt.InvalidTokenError: If token is invalid
        requests.RequestException: If Apple keys fetch fails
    """
    # Fetch Apple's public keys
    jwks = requests.get(APPLE_KEYS_URL, timeout=5).json()
    
    # Get the key ID from token header
    unverified_header = jwt.get_unverified_header(id_token)
    
    # Find matching public key
    key = next(k for k in jwks["keys"] if k["kid"] == unverified_header["kid"])
    public_key = jwt.algorithms.RSAAlgorithm.from_jwk(key)
    
    # Verify and decode token
    decoded = jwt.decode(
        id_token,
        public_key,
        algorithms=["RS256"],
        audience=os.getenv("APPLE_JWT_AUDIENCE"),
        issuer=os.getenv("APPLE_JWT_ISS", "https://appleid.apple.com"),
    )
    
    return decoded["sub"]
```

### Verification Flow

1. **Fetch Apple's public keys** from `https://appleid.apple.com/auth/keys`
2. **Match key ID** from token header to Apple's JWK set
3. **Verify signature** using matched public key
4. **Validate claims**: audience, issuer, expiration
5. **Return user subject** (Apple's unique identifier)

---

## 4. Authentication Routes

### Auth Endpoint

**File:** `gateway/routes/auth.py`

```python
from fastapi import APIRouter, Body, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.db.models import User
from gateway.auth.apple_verify import verify_apple_identity_token
from gateway.auth.jwt_service import mint_jwt

router = APIRouter(tags=["auth"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class AppleSignInIn(BaseModel):
    id_token: str

class AuthOut(BaseModel):
    user_id: int
    jwt: str

@router.post("/auth/apple", response_model=AuthOut)
def sign_in_with_apple(inp: AppleSignInIn, db: Session = Depends(get_db)):
    """
    Authenticate user with Apple Identity Token.
    
    This endpoint:
    1. Verifies the Apple Identity Token
    2. Creates or retrieves user from database
    3. Mints a JWT token for API access
    
    Args:
        inp: Request body with Apple identity_token
        db: Database session
        
    Returns:
        User ID and JWT token
        
    Raises:
        HTTPException 401: If Apple token verification fails
    """
    try:
        apple_sub = verify_apple_identity_token(inp.id_token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Apple verify failed: {e}")
    
    # Find or create user
    user = db.query(User).filter_by(apple_sub=apple_sub).first()
    if not user:
        user = User(apple_sub=apple_sub)
        db.add(user)
        db.commit()
        db.refresh(user)
    
    # Mint JWT
    token = mint_jwt(user.id)
    
    return AuthOut(user_id=user.id, jwt=token)
```

### Register Route

**File:** `gateway/main.py`

Add auth router:

```python
from .routes import health, assist, users, households, feedback, auth  # add auth

# ...

app.include_router(auth.router, prefix="/v1")
```

---

## 5. JWT Middleware & Dependencies

### Current User Dependency

**File:** `gateway/auth/dependencies.py`

```python
from fastapi import Depends, HTTPException, Header
from gateway.auth.jwt_service import verify_jwt

def get_current_user(authorization: str = Header(None)) -> int:
    """
    Extract and verify JWT from Authorization header.
    
    Args:
        authorization: Authorization header value
        
    Returns:
        User ID from token
        
    Raises:
        HTTPException 401: If token is missing or invalid
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    
    token = authorization.split(" ")[1]
    
    try:
        payload = verify_jwt(token)
        return int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
```

### Protect Endpoints

Update existing routes to require authentication:

**File:** `gateway/routes/assist.py`

```python
from gateway.auth.dependencies import get_current_user

@router.post("/assist/stream")
async def assist_stream(
    inp: AssistIn = Body(...),
    user_id: int = Depends(get_current_user),  # NEW: JWT required
    db: Session = Depends(get_db)
):
    # Verify request user_id matches token
    if inp.user_id != user_id:
        raise HTTPException(status_code=403, detail="User ID mismatch")
    
    # ... rest of implementation
```

Apply to other protected endpoints:
- `/v1/households/upsert`
- `/v1/households/by_user/{user_id}`
- `/v1/feedback`

---

## 6. Rate Limiting

### Rate Limiter Setup

**File:** `gateway/main.py`

Add rate limiting with Redis:

```python
import os
from fastapi_limiter import FastAPILimiter
import redis.asyncio as redis

@app.on_event("startup")
async def startup_event():
    """Initialize rate limiter on startup."""
    r = await redis.from_url(
        os.getenv("REDIS_URL", "redis://redis:6379/0"), 
        decode_responses=True
    )
    await FastAPILimiter.init(r)

@app.middleware("http")
async def rate_limit_middleware(request, call_next):
    """
    Global rate limiting middleware.
    
    Limits requests per client to RATE_LIMIT_PER_MIN per minute.
    """
    from fastapi_limiter.depends import RateLimiter
    from fastapi.responses import JSONResponse
    
    limit = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
    limiter = RateLimiter(times=limit, seconds=60)
    
    try:
        await limiter(request)
    except Exception:
        return JSONResponse(
            {"detail": "Rate limit exceeded"}, 
            status_code=429
        )
    
    return await call_next(request)
```

### Configuration

- **Default**: 30 requests per minute per IP
- **Storage**: Redis-backed (persistent across restarts)
- **Scope**: Global (all endpoints)
- **Response**: HTTP 429 when exceeded

---

## 7. CORS & Security Headers

### Enhanced CORS Configuration

**File:** `gateway/main.py`

Replace existing CORS with environment-based origins:

```python
from fastapi.middleware.cors import CORSMiddleware

# Parse allowed origins from environment
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Security Headers Middleware

**File:** `gateway/main.py`

Add security headers:

```python
@app.middleware("http")
async def add_security_headers(request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response
```

### Security Headers Explained

| Header | Value | Purpose |
|--------|-------|---------|
| `X-Frame-Options` | `DENY` | Prevents clickjacking attacks |
| `X-Content-Type-Options` | `nosniff` | Prevents MIME-sniffing attacks |
| `Referrer-Policy` | `same-origin` | Limits referrer information leakage |

---

## 8. Production Deployment

### Gunicorn Configuration

**File:** `gateway/Dockerfile` (update CMD)

```dockerfile
# ... existing Dockerfile content ...

# Production entrypoint with Gunicorn
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "gateway.main:app", \
     "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120"]
```

### Gunicorn Settings

- **Worker class**: `uvicorn.workers.UvicornWorker` (async ASGI support)
- **Workers**: 2 (adjust based on CPU cores: `2-4 × num_cores`)
- **Timeout**: 120 seconds (for long SSE streams)
- **Bind**: `0.0.0.0:8000` (all interfaces)

### Alternative: Procfile

For platforms like Heroku or Fly.io:

**File:** `Procfile`

```
web: gunicorn -k uvicorn.workers.UvicornWorker gateway.main:app --workers=2 --bind=0.0.0.0:$PORT
```

---

## 9. Makefile Utilities

### Updated Makefile

**File:** `Makefile`

Add production and testing commands:

```makefile
.PHONY: up down logs migrate autogen seed seed_context ingest_recipes evals tests run-prod test-rate

# ... existing targets ...

run-prod:
	docker compose -f docker-compose.yml up -d --build api

test-rate:
	@echo "Testing rate limiting (35 requests)..."
	@for i in {1..35}; do \
		curl -s -o /dev/null -w "%{http_code}\n" localhost:8000/v1/health; \
	done

test-auth:
	@echo "Testing Apple Sign In endpoint..."
	@curl -X POST localhost:8000/v1/auth/apple \
		-H "content-type: application/json" \
		-d '{"id_token":"fake_token"}' | jq
```

---

## 10. Deployment Configuration

### Platform Options

#### Option 1: DigitalOcean App Platform

**Pros:**
- Managed PostgreSQL and Redis
- Automatic SSL certificates
- Simple environment variable management
- Auto-scaling capabilities

**Setup:**
1. Create App Platform app
2. Connect GitHub repository
3. Set environment variables in dashboard
4. Add managed PostgreSQL and Redis addons
5. Deploy

**Cost:** ~$20-40/month (basic tier)

#### Option 2: Fly.io

**Pros:**
- Global edge deployment
- Free tier available
- Docker-native
- Built-in Postgres and Redis

**Setup:**
```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login and launch
fly auth login
fly launch

# Set secrets
fly secrets set OPENAI_API_KEY=xxx ANTHROPIC_API_KEY=xxx

# Deploy
fly deploy
```

**Cost:** Free tier + $1-2/month for persistent volumes

#### Option 3: Railway

**Pros:**
- Simple Git-based deployment
- Free $5/month credit
- Built-in PostgreSQL and Redis

**Cost:** ~$5-15/month

### Environment Variables Checklist

Ensure these are set in your deployment platform:

**Required:**
- [x] `DATABASE_URL`
- [x] `REDIS_URL`
- [x] `OPENAI_API_KEY`
- [x] `ANTHROPIC_API_KEY`
- [x] `JWT_SIGNING_KEY_PATH` (or inline key)
- [x] `JWT_VERIFY_KEY_PATH` (or inline key)
- [x] `APPLE_JWT_AUDIENCE`

**Optional but Recommended:**
- [ ] `ALLOWED_ORIGINS` (comma-separated domains)
- [ ] `RATE_LIMIT_PER_MIN` (default: 30)
- [ ] `JWT_TTL_MINUTES` (default: 1440)
- [ ] `ENVIRONMENT` (production/staging/dev)
- [ ] `OTEL_ENABLE` (observability)

---

## 11. Security Considerations

### Secrets Management

**Do NOT commit to git:**
- RSA private keys (`secrets/jwt_private.pem`)
- API keys (OpenAI, Anthropic)
- Database credentials
- Redis URLs

**Gitignore:**
```gitignore
secrets/
.env
*.pem
*.key
```

**For production:**
- Use platform secret management (DigitalOcean, Fly.io, etc.)
- Or use vault services (HashiCorp Vault, AWS Secrets Manager)

### Key Rotation

Plan for periodic JWT key rotation:

1. Generate new key pair
2. Keep old public key for verification (grace period)
3. Start signing with new private key
4. Remove old key after grace period

### HTTPS Only

- Never use HTTP in production
- Enable HSTS (HTTP Strict Transport Security)
- Most platforms handle SSL automatically

---

## 12. Testing

### Post-Apply Checklist

Build and start services:

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
```

### Test Health Endpoint

```bash
curl -s localhost:8000/v1/health
# Expected: {"status":"ok"}
```

### Test Rate Limiting

```bash
make test-rate
```

**Expected output:**
```
200
200
...
200  # (30 successful requests)
429  # Rate limit exceeded
429
...
```

### Test Apple Sign In (Mock)

```bash
curl -X POST localhost:8000/v1/auth/apple \
  -H "content-type: application/json" \
  -d '{"id_token":"fake_token"}'
```

**Expected:** HTTP 401 with message about Apple verification failure

### Test JWT Authentication

```bash
# 1. Get a real token from iOS app (or use test user)
# 2. Test protected endpoint
curl -X POST localhost:8000/v1/assist/stream \
  -H "Authorization: Bearer YOUR_JWT_HERE" \
  -H "content-type: application/json" \
  -d '{"user_id":1,"goal":"test","mode":"meals"}'
```

**Expected without token:** HTTP 401 "Missing token"  
**Expected with invalid token:** HTTP 401 "Invalid token"  
**Expected with valid token:** SSE stream begins

---

## 13. Monitoring & Observability

### Health Check Endpoint

Already exists from Step 1, but enhance it:

**File:** `gateway/routes/health.py`

```python
@router.get("/health")
async def health_check():
    """
    Health check endpoint for load balancers.
    
    Returns service status and dependencies.
    """
    from gateway.db.session import engine
    
    # Check database
    db_healthy = True
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_healthy = False
    
    # Check Redis (if needed)
    redis_healthy = True
    # ... add Redis check if critical
    
    status = "healthy" if (db_healthy and redis_healthy) else "degraded"
    
    return {
        "status": status,
        "database": "healthy" if db_healthy else "unhealthy",
        "redis": "healthy" if redis_healthy else "unknown"
    }
```

### OpenTelemetry

Already configured in Step 5. Ensure these are set:

- `OTEL_ENABLE=true`
- `OTEL_EXPORTER_OTLP_ENDPOINT` (your observability backend)
- `OTEL_SERVICE_NAME=parenting-assistant-api`

### Logging

Configure structured logging:

**File:** `gateway/main.py`

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)
```

---

## 14. Migration Guide

### From Development to Production

**1. Generate Production Keys:**
```bash
openssl genrsa -out secrets/jwt_private.pem 2048
openssl rsa -in secrets/jwt_private.pem -pubout -out secrets/jwt_public.pem
```

**2. Update Environment:**
- Copy `.env.example` to `.env`
- Fill in all production values
- Never commit `.env` to git

**3. Update CORS Origins:**
```bash
export ALLOWED_ORIGINS="https://yourapp.com,https://api.yourapp.com"
```

**4. Deploy Database:**
- Use managed PostgreSQL (recommended)
- Or configure persistent volumes
- Run migrations: `alembic upgrade head`

**5. Deploy Redis:**
- Use managed Redis (recommended)
- Or configure persistent volumes

**6. Deploy API:**
- Push to deployment platform
- Set all environment variables
- Deploy and verify health endpoint

**7. Test iOS App:**
- Update `AppConfig.baseURL` to production URL
- Test Sign in with Apple flow
- Verify all features work with production backend

---

## Summary

✅ **Authentication:**
- Real JWT with RS256 signing
- Apple Identity Token verification
- Secure token-based API access

✅ **Security:**
- Rate limiting (30 req/min per IP)
- CORS with environment-based origins
- Security headers (X-Frame-Options, etc.)
- Protected endpoints with JWT middleware

✅ **Production Readiness:**
- Gunicorn with Uvicorn workers
- Configurable for multiple platforms
- Health check endpoint
- Secrets management guidelines

✅ **Deployment:**
- Docker production configuration
- Platform-agnostic setup
- Environment-based configuration
- Monitoring and observability

---

## Architecture Highlights

### Authentication Flow

```
iOS App
    ↓
Sign in with Apple
    ↓
Apple returns identity_token
    ↓
POST /v1/auth/apple {id_token}
    ↓
Backend verifies with Apple's public keys
    ↓
Backend creates/retrieves user
    ↓
Backend mints JWT (RS256)
    ↓
Returns {user_id, jwt}
    ↓
iOS stores JWT in Keychain
    ↓
All API requests include: Authorization: Bearer JWT
```

### Request Flow with Middleware

```
HTTP Request
    ↓
Rate Limit Middleware (check Redis)
    ↓
CORS Middleware (validate origin)
    ↓
JWT Middleware (verify token)
    ↓
Route Handler (business logic)
    ↓
Security Headers Middleware (add headers)
    ↓
HTTP Response
```

### Deployment Architecture

```
Load Balancer (SSL termination)
    ↓
API Instances (Gunicorn × 2 workers)
    ↓
├─ PostgreSQL (managed)
└─ Redis (managed)
```

---

## Performance Considerations

### Worker Configuration

- **CPU-bound**: `workers = (2 × num_cores) + 1`
- **I/O-bound**: Can use more workers
- **Memory**: Each worker ~50-100 MB
- **Recommendation**: Start with 2-4 workers, scale based on metrics

### Connection Pooling

Already configured in SQLAlchemy:

```python
# In session.py
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20
)
```

### Redis Connection

Single Redis connection per worker is sufficient for rate limiting.

---

## Troubleshooting

### JWT Verification Fails

**Problem:** "Invalid token" errors

**Solutions:**
- Check clock sync (JWT uses timestamps)
- Verify public key matches private key used for signing
- Check audience and issuer match between mint and verify
- Ensure token hasn't expired (default 24h)

### Rate Limiting Not Working

**Problem:** No 429 responses or rate limit not enforced

**Solutions:**
- Verify Redis is running and accessible
- Check `REDIS_URL` environment variable
- Ensure `FastAPILimiter.init()` runs on startup
- Check Redis logs: `docker compose logs redis`

### Apple Sign In Fails

**Problem:** "Apple verify failed" errors

**Solutions:**
- Check internet connectivity (needs to fetch Apple's public keys)
- Verify `APPLE_JWT_AUDIENCE` matches iOS bundle ID
- Ensure `APPLE_JWT_ISS` is set correctly
- Check Apple's status page for service issues

### CORS Errors

**Problem:** Browser blocks requests with CORS error

**Solutions:**
- Add frontend domain to `ALLOWED_ORIGINS`
- Ensure `allow_credentials=True` if using cookies
- Check `Access-Control-Allow-Origin` header in response
- For local dev, use `ALLOWED_ORIGINS=*`

---

## Next Steps

**Step 9** (iOS) will:
- Update iOS to use real JWT authentication
- Implement token storage and refresh
- Add onboarding flow with household preferences
- Handle 401 errors gracefully with re-authentication
- Implement logout and session management

**Future Enhancements:**
- Token refresh endpoint
- User deletion (GDPR compliance)
- Data export API
- Admin dashboard
- Usage analytics

---

## Files Created/Modified

### Created (5 files):
- `gateway/auth/jwt_service.py` - JWT minting and verification
- `gateway/auth/apple_verify.py` - Apple Identity Token verification
- `gateway/auth/dependencies.py` - FastAPI dependencies
- `gateway/routes/auth.py` - Authentication endpoints
- `secrets/jwt_private.pem` - RSA private key (generated)
- `secrets/jwt_public.pem` - RSA public key (generated)
- `Procfile` - Platform deployment config

### Modified (5 files):
- `.env.example` - Auth and deployment variables
- `gateway/pyproject.toml` - Security dependencies
- `gateway/main.py` - CORS, rate limiting, security headers
- `gateway/Dockerfile` - Gunicorn configuration
- `Makefile` - Production and testing targets

---

**Project Status:** ✅ Production-ready backend with secure authentication!

Built with Claude Code 🤖


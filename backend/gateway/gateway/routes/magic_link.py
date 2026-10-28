"""Magic Link Authentication Routes — M5.2.

Provides passwordless email auth for the web dashboard.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from gateway.db.session import SessionLocal
from gateway.db.models import User
from gateway.auth.magic_link import generate_magic_token, verify_magic_token, send_magic_link_email
from gateway.auth.jwt_service import mint_jwt
from gateway.rate_limit import rate_limiter
from gateway.services import analytics

router = APIRouter(prefix="/auth/magic-link", tags=["auth"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class MagicLinkRequestIn(BaseModel):
    email: EmailStr


class MagicLinkRequestOut(BaseModel):
    message: str


class MagicLinkVerifyIn(BaseModel):
    token: str


class MagicLinkVerifyOut(BaseModel):
    user_id: int
    jwt: str


@router.post("/request", response_model=MagicLinkRequestOut, dependencies=[Depends(rate_limiter)])
def request_magic_link(inp: MagicLinkRequestIn, request: Request):
    """
    Request a magic link email for web dashboard sign-in.

    Always returns success to prevent email enumeration.
    In development (no RESEND_API_KEY), the link is logged to console.
    """
    email = inp.email.lower().strip()

    try:
        token = generate_magic_token(email)
        send_magic_link_email(email, token)
    except RuntimeError:
        # Redis unavailable — still return success to avoid leaking info
        pass

    return MagicLinkRequestOut(
        message="If an account exists, a sign-in link has been sent to your email."
    )


@router.post("/verify", response_model=MagicLinkVerifyOut, dependencies=[Depends(rate_limiter)])
def verify_magic_link(inp: MagicLinkVerifyIn, request: Request, db: Session = Depends(get_db)):
    """
    Verify a magic link token and return a JWT.

    Finds or creates a user by email, then mints a JWT.
    Token is consumed on successful verification (one-time use).
    """
    try:
        email = verify_magic_token(inp.token)
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=401, detail=str(e))

    # Find user by email or create new one
    user = db.query(User).filter(User.email == email).first()
    is_new = user is None

    if is_new:
        user = User(email=email)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Mint JWT
    token = mint_jwt(user.id)

    # Analytics
    analytics.identify(user.id, {"platform": "web"})
    if is_new:
        analytics.capture(user.id, "user_signed_up", {"method": "magic_link"})
    analytics.capture(user.id, "user_signed_in", {"method": "magic_link"})

    return MagicLinkVerifyOut(user_id=user.id, jwt=token)

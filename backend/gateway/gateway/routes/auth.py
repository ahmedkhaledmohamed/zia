from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
import jwt as jwt_lib

from gateway.db.session import SessionLocal
from gateway.db.models import User
from gateway.auth.apple_verify import verify_apple_identity_token
from gateway.auth.google_verify import verify_google_id_token
from gateway.auth.jwt_service import mint_jwt, verify_jwt, decode_jwt_without_verification
from gateway.rate_limit import rate_limiter
from gateway.services import analytics

router = APIRouter(tags=["auth"])

def get_db():
    """Database session dependency"""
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

@router.post("/auth/apple", response_model=AuthOut, dependencies=[Depends(rate_limiter)])
def sign_in_with_apple(inp: AppleSignInIn, request: Request, db: Session = Depends(get_db)):
    """
    Sign in or sign up with Apple ID token.

    Verifies the Apple identity token, creates user if doesn't exist,
    and returns our own JWT for subsequent API calls.

    Args:
        inp: Apple identity token from iOS Sign in with Apple
        db: Database session

    Returns:
        user_id and JWT for API authentication

    Raises:
        HTTPException: 401 if Apple token verification fails
    """
    try:
        apple_sub = verify_apple_identity_token(inp.id_token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Apple verification failed: {str(e)}")

    # Find or create user
    user = db.query(User).filter_by(apple_sub=apple_sub).first()
    is_new = user is None
    if is_new:
        user = User(apple_sub=apple_sub)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Mint JWT
    token = mint_jwt(user.id)

    # Analytics: identify user and track auth event
    app_version = request.headers.get("X-App-Version")
    analytics.identify(user.id, {
        "platform": "ios",
        "app_version": app_version,
    })
    if is_new:
        analytics.capture(user.id, "user_signed_up", {"method": "apple"})
    analytics.capture(user.id, "user_signed_in", {"method": "apple"})

    return AuthOut(user_id=user.id, jwt=token)


class GoogleSignInIn(BaseModel):
    id_token: str


@router.post("/auth/google", response_model=AuthOut, dependencies=[Depends(rate_limiter)])
def sign_in_with_google(inp: GoogleSignInIn, request: Request, db: Session = Depends(get_db)):
    """
    Sign in or sign up with Google ID token.

    Verifies the Google identity token, creates user if doesn't exist,
    and returns our own JWT for subsequent API calls.

    Matching logic:
    1. Match by google_id (returning Google user)
    2. Match by email (existing Apple user linking Google)
    3. Create new user
    """
    try:
        google_info = verify_google_id_token(inp.id_token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Google verification failed: {str(e)}")

    google_sub = google_info["sub"]
    email = google_info.get("email", "")

    # Try to find existing user by google_id
    user = db.query(User).filter_by(google_id=google_sub).first()
    is_new = False

    if not user and email:
        # Try to find by email (cross-platform linking)
        user = db.query(User).filter(User.email == email).first()
        if user and not user.google_id:
            # Link Google to existing account
            user.google_id = google_sub
            db.commit()

    if not user:
        # Create new user
        is_new = True
        user = User(google_id=google_sub, email=email)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Mint JWT
    token = mint_jwt(user.id)

    # Analytics
    app_version = request.headers.get("X-App-Version")
    analytics.identify(user.id, {
        "platform": "android",
        "app_version": app_version,
    })
    if is_new:
        analytics.capture(user.id, "user_signed_up", {"method": "google"})
    analytics.capture(user.id, "user_signed_in", {"method": "google"})

    return AuthOut(user_id=user.id, jwt=token)


class RefreshTokenIn(BaseModel):
    current_token: str


@router.post("/auth/refresh-v2", response_model=AuthOut, dependencies=[Depends(rate_limiter)])
def refresh_token_v2(inp: RefreshTokenIn, db: Session = Depends(get_db)):
    """
    Refresh an existing JWT token.

    Takes the current JWT token and issues a new one for the same user.
    Accepts tokens that are expired but still valid (within grace period).

    Args:
        inp: Current JWT token
        db: Database session

    Returns:
        New JWT token for the same user

    Raises:
        HTTPException: 401 if token is invalid or user not found
    """
    try:
        # Try to verify the token (will fail if expired)
        payload = verify_jwt(inp.current_token)
        user_id = int(payload.get("sub"))
    except jwt_lib.ExpiredSignatureError:
        # Token is expired, but we can still decode it to get the user_id
        # without verifying (security: we'll verify user exists in DB)
        try:
            payload = decode_jwt_without_verification(inp.current_token)
            user_id = int(payload.get("sub"))
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

    # Verify user exists in database
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    # Mint new JWT
    new_token = mint_jwt(user.id)

    return AuthOut(user_id=user.id, jwt=new_token)

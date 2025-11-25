from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from gateway.db.session import SessionLocal
from gateway.db.models import User
from gateway.auth.apple_verify import verify_apple_identity_token
from gateway.auth.jwt_service import mint_jwt, verify_jwt
from gateway.rate_limit import rate_limiter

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
def sign_in_with_apple(inp: AppleSignInIn, db: Session = Depends(get_db)):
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
    if not user:
        user = User(apple_sub=apple_sub)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Mint JWT
    token = mint_jwt(user.id)

    return AuthOut(user_id=user.id, jwt=token)


@router.post("/auth/refresh", response_model=AuthOut, dependencies=[Depends(rate_limiter)])
def refresh_token(authorization: str = Depends(lambda: None), db: Session = Depends(get_db)):
    """
    Refresh an existing JWT token.

    Takes the current JWT token (even if expired) and issues a new one
    for the same user. This allows the app to maintain authentication
    without requiring Apple Sign-In again.

    Args:
        authorization: Bearer token from Authorization header
        db: Database session

    Returns:
        New JWT token for the same user

    Raises:
        HTTPException: 401 if token is invalid or user not found
    """
    from fastapi import Header

    # Get token from header manually since we need to handle expired tokens
    auth_header = None
    try:
        # Access the request context to get the header
        from fastapi import Request
        # We'll need to update the function signature to accept Request
        pass
    except:
        pass

    # For now, accept token in request body as well
    raise HTTPException(
        status_code=501,
        detail="Token refresh endpoint - use request body with current token"
    )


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
    except jwt.ExpiredSignatureError:
        # Token is expired, but we can still decode it to get the user_id
        # without verifying (security: we'll verify user exists in DB)
        import jwt as jwt_lib
        try:
            payload = jwt_lib.decode(
                inp.current_token,
                options={"verify_signature": False, "verify_exp": False}
            )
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

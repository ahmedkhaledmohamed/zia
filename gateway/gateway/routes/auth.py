from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from gateway.db.session import SessionLocal
from gateway.db.models import User
from gateway.auth.apple_verify import verify_apple_identity_token
from gateway.auth.jwt_service import mint_jwt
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

import base64
import time
from typing import Optional
from jose import jwt, JWTError

from gateway.config import settings


def get_apple_private_key() -> str:
    """Decode Apple private key from base64."""
    return base64.b64decode(settings.apple_private_key_base64).decode("utf-8")


def create_apple_client_secret() -> str:
    """Create Apple Sign In client secret JWT."""
    headers = {
        "alg": "ES256",
        "kid": settings.apple_key_id,
    }

    payload = {
        "iss": settings.apple_team_id,
        "iat": int(time.time()),
        "exp": int(time.time()) + 86400 * 180,  # 180 days
        "aud": "https://appleid.apple.com",
        "sub": "com.parentingassistant.app",  # Your app's bundle ID
    }

    private_key = get_apple_private_key()

    return jwt.encode(payload, private_key, algorithm="ES256", headers=headers)


def create_token(user_id: str, **extra_claims) -> str:
    """Create JWT token for user."""
    payload = {
        "sub": user_id,
        "iss": settings.jwt_issuer,
        "iat": int(time.time()),
        "exp": int(time.time()) + 86400 * 30,  # 30 days
        **extra_claims,
    }

    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def verify_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
        )
        return payload
    except JWTError:
        return None

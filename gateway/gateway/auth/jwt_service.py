import os
import jwt
import datetime
from pathlib import Path

def _read_key(path: str) -> str:
    """Read RSA key from file"""
    key_path = Path(path)
    if not key_path.exists():
        raise FileNotFoundError(f"JWT key not found: {path}")
    with open(key_path, "r") as f:
        return f.read()

# Load keys from environment or default paths
PRIVATE_KEY_PATH = os.getenv("JWT_SIGNING_KEY_PATH", "secrets/jwt_private.pem")
PUBLIC_KEY_PATH = os.getenv("JWT_VERIFY_KEY_PATH", "secrets/jwt_public.pem")

try:
    PRIVATE_KEY = _read_key(PRIVATE_KEY_PATH)
    PUBLIC_KEY = _read_key(PUBLIC_KEY_PATH)
except FileNotFoundError as e:
    print(f"Warning: {e}. JWT auth will not work until keys are configured.")
    PRIVATE_KEY = None
    PUBLIC_KEY = None

TTL = int(os.getenv("JWT_TTL_MINUTES", "1440"))

def mint_jwt(user_id: int) -> str:
    """Mint a JWT for a user"""
    if not PRIVATE_KEY:
        raise RuntimeError("JWT private key not configured")

    payload = {
        "sub": str(user_id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=TTL),
        "iss": "parenting-assistant",
        "aud": os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant")
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")

def verify_jwt(token: str) -> dict:
    """Verify and decode a JWT"""
    if not PUBLIC_KEY:
        raise RuntimeError("JWT public key not configured")

    return jwt.decode(
        token,
        PUBLIC_KEY,
        algorithms=["RS256"],
        audience=os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant")
    )

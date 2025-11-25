import os
import jwt
import datetime

def _read_key_from_env_or_file(env_var: str, path_var: str) -> str:
    """
    Read JWT key from environment variable or file path.
    Prefer full PEM in env (easy to store as DO secret); fallback to file path.
    """
    pem = os.getenv(env_var)
    if pem:
        return pem.replace("\\n", "\n")
    path = os.getenv(path_var, "")
    if path and os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    raise RuntimeError(f"Missing JWT key; set {env_var} or provide file at {path_var}")

PRIVATE_KEY = _read_key_from_env_or_file("JWT_PRIVATE_PEM", "JWT_SIGNING_KEY_PATH")
PUBLIC_KEY  = _read_key_from_env_or_file("JWT_PUBLIC_PEM",  "JWT_VERIFY_KEY_PATH")
TTL = int(os.getenv("JWT_TTL_MINUTES", "1440"))
AUD = os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant")

def mint_jwt(user_id: int) -> str:
    """Mint a JWT for a user"""
    payload = {
        "sub": str(user_id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=TTL),
        "iss": "parenting-assistant",
        "aud": AUD
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")

def verify_jwt(token: str) -> dict:
    """Verify and decode a JWT"""
    return jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"], audience=AUD)


def decode_jwt_without_verification(token: str) -> dict:
    """
    Decode JWT without verification (for expired tokens during refresh).
    WARNING: Only use this for token refresh flow where user is verified in DB.
    """
    return jwt.decode(token, options={"verify_signature": False, "verify_exp": False})


def get_token_expiry(token: str) -> datetime.datetime:
    """Get the expiry datetime from a JWT token (without full verification)"""
    payload = decode_jwt_without_verification(token)
    exp_timestamp = payload.get("exp")
    if not exp_timestamp:
        raise ValueError("Token has no expiry")
    return datetime.datetime.fromtimestamp(exp_timestamp, tz=datetime.timezone.utc)


def is_token_expired(token: str) -> bool:
    """Check if a JWT token is expired"""
    try:
        expiry = get_token_expiry(token)
        return datetime.datetime.now(datetime.timezone.utc) >= expiry
    except:
        return True  # If we can't decode, treat as expired

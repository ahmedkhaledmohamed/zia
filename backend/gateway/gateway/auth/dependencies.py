from fastapi import Depends, HTTPException, Header
from gateway.auth.jwt_service import verify_jwt

def get_current_user(authorization: str = Header(None)) -> int:
    """
    FastAPI dependency to extract and verify JWT from Authorization header.

    Returns:
        user_id: Integer user ID from JWT sub claim

    Raises:
        HTTPException: 401 if token is missing or invalid
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")

    token = authorization.split(" ")[1]

    try:
        payload = verify_jwt(token)
        user_id = int(payload["sub"])

        # M0.2: Set Sentry user context for error attribution
        try:
            import sentry_sdk
            sentry_sdk.set_user({"id": str(user_id)})
        except Exception:
            pass  # Sentry may not be initialized

        return user_id
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

"""
Google Sign In token verification — M5.1.

Verifies Google ID tokens for Android/web authentication.
"""
import os
import requests

GOOGLE_TOKEN_INFO_URL = "https://oauth2.googleapis.com/tokeninfo"


def verify_google_id_token(id_token: str) -> dict:
    """
    Verify a Google ID token and return user info.

    Uses Google's tokeninfo endpoint to validate the token
    and extract user claims.

    Args:
        id_token: Google ID token from client-side sign-in

    Returns:
        Dict with keys: sub, email, name (if available)

    Raises:
        ValueError: If token is invalid, expired, or audience mismatch
        requests.RequestException: If Google API is unreachable
    """
    expected_client_id = os.getenv("GOOGLE_CLIENT_ID")

    response = requests.get(
        GOOGLE_TOKEN_INFO_URL,
        params={"id_token": id_token},
        timeout=5,
    )

    if response.status_code != 200:
        raise ValueError(f"Google token verification failed: {response.text}")

    payload = response.json()

    # Verify audience matches our client ID (if configured)
    if expected_client_id:
        token_aud = payload.get("aud", "")
        if token_aud != expected_client_id:
            raise ValueError(
                f"Token audience mismatch: expected {expected_client_id}, got {token_aud}"
            )

    # Verify token is not expired (Google's endpoint handles this, but double-check)
    if "error_description" in payload:
        raise ValueError(f"Invalid token: {payload['error_description']}")

    sub = payload.get("sub")
    if not sub:
        raise ValueError("Token missing 'sub' claim")

    return {
        "sub": sub,
        "email": payload.get("email", ""),
        "name": payload.get("name", ""),
    }

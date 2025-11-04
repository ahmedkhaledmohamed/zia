import os
import jwt
import requests
from jwt.algorithms import RSAAlgorithm

APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"

def verify_apple_identity_token(id_token: str) -> str:
    """
    Verify Apple Sign In identity token and return Apple user sub.

    Validates:
    - Token signature using Apple's public keys
    - Token claims (audience, issuer, expiration)

    Returns:
        Apple user sub (unique identifier)

    Raises:
        jwt.InvalidTokenError: If token is invalid
        requests.RequestException: If can't fetch Apple keys
    """
    # Fetch Apple's public keys
    response = requests.get(APPLE_KEYS_URL, timeout=5)
    response.raise_for_status()
    jwks = response.json()

    # Get the key ID from token header
    unverified_header = jwt.get_unverified_header(id_token)
    kid = unverified_header.get("kid")

    if not kid:
        raise jwt.InvalidTokenError("Token missing 'kid' in header")

    # Find matching public key
    key = next((k for k in jwks["keys"] if k["kid"] == kid), None)
    if not key:
        raise jwt.InvalidTokenError(f"No matching public key found for kid: {kid}")

    # Convert JWK to PEM format
    public_key = RSAAlgorithm.from_jwk(key)

    # Verify and decode token
    decoded = jwt.decode(
        id_token,
        public_key,
        algorithms=["RS256"],
        audience=os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant"),
        issuer=os.getenv("APPLE_JWT_ISS", "https://appleid.apple.com"),
    )

    return decoded["sub"]

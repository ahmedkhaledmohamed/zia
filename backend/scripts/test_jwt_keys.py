#!/usr/bin/env python3
"""
Test JWT key generation and verification locally before deploying.

Usage:
    python scripts/test_jwt_keys.py
"""
import os
import sys
import jwt
import datetime

def read_key(path: str) -> str:
    """Read a key file"""
    if not os.path.exists(path):
        print(f"❌ Key file not found: {path}")
        print(f"   Run: openssl genrsa -out secrets/jwt_private.pem 2048")
        print(f"   Then: openssl rsa -in secrets/jwt_private.pem -pubout -out secrets/jwt_public.pem")
        sys.exit(1)
    with open(path, 'r') as f:
        return f.read()

def test_jwt_keys():
    """Test JWT key pair locally"""
    print("🔐 Testing JWT Key Pair\n")

    # Paths
    private_key_path = "secrets/jwt_private.pem"
    public_key_path = "secrets/jwt_public.pem"

    # Read keys
    print(f"📖 Reading keys from {private_key_path} and {public_key_path}...")
    private_key = read_key(private_key_path)
    public_key = read_key(public_key_path)
    print("✅ Keys loaded successfully\n")

    # Configuration
    audience = os.getenv("APPLE_JWT_AUDIENCE", "com.yourcompany.ParentingAssistant")
    issuer = "parenting-assistant"
    ttl_minutes = int(os.getenv("JWT_TTL_MINUTES", "1440"))

    print(f"⚙️  Configuration:")
    print(f"   Audience: {audience}")
    print(f"   Issuer: {issuer}")
    print(f"   TTL: {ttl_minutes} minutes\n")

    # Test user
    test_user_id = 12345

    # Mint JWT
    print(f"🎫 Minting JWT for user {test_user_id}...")
    payload = {
        "sub": str(test_user_id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=ttl_minutes),
        "iss": issuer,
        "aud": audience
    }

    try:
        token = jwt.encode(payload, private_key, algorithm="RS256")
        print(f"✅ JWT minted successfully")
        print(f"   Token (first 50 chars): {token[:50]}...\n")
    except Exception as e:
        print(f"❌ Failed to mint JWT: {e}")
        sys.exit(1)

    # Verify JWT
    print(f"🔍 Verifying JWT...")
    try:
        decoded = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=audience
        )
        print(f"✅ JWT verified successfully")
        print(f"   Decoded payload: {decoded}\n")
    except Exception as e:
        print(f"❌ Failed to verify JWT: {e}")
        sys.exit(1)

    # Check payload contents
    print(f"📋 Payload validation:")
    assert decoded["sub"] == str(test_user_id), "User ID mismatch"
    print(f"   ✅ User ID matches: {decoded['sub']}")
    assert decoded["iss"] == issuer, "Issuer mismatch"
    print(f"   ✅ Issuer matches: {decoded['iss']}")
    assert decoded["aud"] == audience, "Audience mismatch"
    print(f"   ✅ Audience matches: {decoded['aud']}")

    # Print environment variable format for DO
    print("\n" + "="*70)
    print("🌐 For DigitalOcean Environment Variables:")
    print("="*70)

    # Convert to escaped format
    private_escaped = private_key.replace('\n', '\\n')
    public_escaped = public_key.replace('\n', '\\n')

    print("\nJWT_PRIVATE_PEM (mark as Secret):")
    print("-" * 70)
    print(private_escaped)
    print("\nJWT_PUBLIC_PEM (mark as Secret):")
    print("-" * 70)
    print(public_escaped)

    print("\n" + "="*70)
    print("✅ All tests passed! Keys are ready for deployment.")
    print("="*70)

if __name__ == "__main__":
    test_jwt_keys()

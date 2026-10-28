#!/usr/bin/env python3
"""
Create a test JWT token for API authentication.

This script generates a JWT token for testing purposes.
You'll need to provide the JWT private key.

Usage:
    python create_test_token.py [user_id]
"""

import sys
import jwt
import datetime

def create_test_token(user_id: int = 1, private_key_path: str = None):
    """Create a test JWT token."""

    # Try to read private key from various sources
    private_key = None

    if private_key_path:
        try:
            with open(private_key_path, 'r') as f:
                private_key = f.read()
            print(f"✓ Loaded private key from {private_key_path}")
        except Exception as e:
            print(f"✗ Could not read key file: {e}")

    # Try environment variable
    if not private_key:
        import os
        private_key = os.getenv('JWT_PRIVATE_PEM')
        if private_key:
            private_key = private_key.replace("\\n", "\n")
            print("✓ Using JWT_PRIVATE_PEM from environment")

    if not private_key:
        print("\n❌ No private key found!")
        print("\nOptions:")
        print("1. Set JWT_PRIVATE_PEM environment variable")
        print("2. Provide path to key file as second argument")
        print("3. Use the iOS app to get a real token")
        print("\nFor production testing, you should use a real token from the iOS app.")
        return None

    # Create JWT payload
    payload = {
        "sub": str(user_id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=1440),  # 24 hours
        "iss": "parenting-assistant",
        "aud": "com.yourcompany.ParentingAssistant"
    }

    try:
        token = jwt.encode(payload, private_key, algorithm="RS256")
        print(f"\n✅ JWT token created for user_id={user_id}")
        print(f"\nToken (valid for 24 hours):")
        print(token)
        print(f"\n\nTo use with curl:")
        print(f'export AUTH_TOKEN="{token}"')
        print(f'curl -H "Authorization: Bearer $AUTH_TOKEN" https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/memory/profile')
        return token
    except Exception as e:
        print(f"\n❌ Failed to create token: {e}")
        return None


if __name__ == "__main__":
    user_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    key_path = sys.argv[2] if len(sys.argv) > 2 else None

    print("="*60)
    print("JWT Test Token Generator")
    print("="*60)
    print(f"\nCreating token for user_id={user_id}...")

    token = create_test_token(user_id, key_path)

    if not token:
        print("\n💡 Alternative: Use your iOS app to sign in and get a real token")
        print("   Or ask your team for a test token from production")

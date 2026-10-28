"""Auth tests for JWT minting, verification, and the get_current_user dependency.

Uses real RSA keys generated in-memory so we can test the full
encode/decode round-trip without touching production secrets.
"""
import datetime
from unittest.mock import patch, MagicMock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

# Generate a throwaway RSA keypair for tests
_private_key_obj = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_TEST_PRIVATE_PEM = _private_key_obj.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode()
_TEST_PUBLIC_PEM = _private_key_obj.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
).decode()
_TEST_AUD = "com.test.ParentingAssistant"


class TestMintAndVerifyJWT:
    """Round-trip tests for mint_jwt / verify_jwt."""

    @patch("gateway.auth.jwt_service.AUD", _TEST_AUD)
    @patch("gateway.auth.jwt_service.PUBLIC_KEY", _TEST_PUBLIC_PEM)
    @patch("gateway.auth.jwt_service.PRIVATE_KEY", _TEST_PRIVATE_PEM)
    def test_mint_and_verify_roundtrip(self):
        from gateway.auth.jwt_service import mint_jwt, verify_jwt

        token = mint_jwt(user_id=42)
        payload = verify_jwt(token)

        assert payload["sub"] == "42"
        assert payload["iss"] == "parenting-assistant"
        assert payload["aud"] == _TEST_AUD

    @patch("gateway.auth.jwt_service.AUD", _TEST_AUD)
    @patch("gateway.auth.jwt_service.PUBLIC_KEY", _TEST_PUBLIC_PEM)
    @patch("gateway.auth.jwt_service.PRIVATE_KEY", _TEST_PRIVATE_PEM)
    def test_verify_rejects_expired_token(self):
        """A token with exp in the past should raise ExpiredSignatureError."""
        payload = {
            "sub": "1",
            "exp": datetime.datetime.utcnow() - datetime.timedelta(hours=1),
            "iss": "parenting-assistant",
            "aud": _TEST_AUD,
        }
        token = jwt.encode(payload, _TEST_PRIVATE_PEM, algorithm="RS256")

        from gateway.auth.jwt_service import verify_jwt

        with pytest.raises(jwt.ExpiredSignatureError):
            verify_jwt(token)

    @patch("gateway.auth.jwt_service.AUD", _TEST_AUD)
    @patch("gateway.auth.jwt_service.PUBLIC_KEY", _TEST_PUBLIC_PEM)
    def test_verify_rejects_wrong_audience(self):
        """A token signed for a different audience should be rejected."""
        payload = {
            "sub": "1",
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
            "iss": "parenting-assistant",
            "aud": "com.wrong.app",
        }
        token = jwt.encode(payload, _TEST_PRIVATE_PEM, algorithm="RS256")

        from gateway.auth.jwt_service import verify_jwt

        with pytest.raises(jwt.InvalidAudienceError):
            verify_jwt(token)


class TestGetCurrentUser:
    """Tests for the FastAPI get_current_user dependency."""

    @patch("gateway.auth.jwt_service.AUD", _TEST_AUD)
    @patch("gateway.auth.jwt_service.PUBLIC_KEY", _TEST_PUBLIC_PEM)
    @patch("gateway.auth.jwt_service.PRIVATE_KEY", _TEST_PRIVATE_PEM)
    def test_extracts_user_id_from_valid_token(self):
        from gateway.auth.jwt_service import mint_jwt
        from gateway.auth.dependencies import get_current_user

        token = mint_jwt(user_id=7)
        user_id = get_current_user(authorization=f"Bearer {token}")

        assert user_id == 7

    def test_raises_401_on_missing_header(self):
        from fastapi import HTTPException
        from gateway.auth.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            get_current_user(authorization=None)
        assert exc_info.value.status_code == 401

    def test_raises_401_on_malformed_header(self):
        from fastapi import HTTPException
        from gateway.auth.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            get_current_user(authorization="Token abc123")
        assert exc_info.value.status_code == 401

    @patch("gateway.auth.jwt_service.AUD", _TEST_AUD)
    @patch("gateway.auth.jwt_service.PUBLIC_KEY", _TEST_PUBLIC_PEM)
    def test_raises_401_on_expired_token(self):
        from fastapi import HTTPException
        from gateway.auth.dependencies import get_current_user

        payload = {
            "sub": "1",
            "exp": datetime.datetime.utcnow() - datetime.timedelta(hours=1),
            "iss": "parenting-assistant",
            "aud": _TEST_AUD,
        }
        token = jwt.encode(payload, _TEST_PRIVATE_PEM, algorithm="RS256")

        with pytest.raises(HTTPException) as exc_info:
            get_current_user(authorization=f"Bearer {token}")
        assert exc_info.value.status_code == 401

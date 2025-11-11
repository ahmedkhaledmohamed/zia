"""Optional field encryption utility.

Provides transparent encryption/decryption for sensitive fields when FIELD_ENC_KEY is set.
Falls back to no encryption if key is not configured.
"""
import os
from typing import Optional

try:
    from cryptography.fernet import Fernet
except Exception:
    Fernet = None

_KEY = os.getenv("FIELD_ENC_KEY")


def _fernet() -> Optional["Fernet"]:
    """Get Fernet instance if encryption is configured."""
    if not _KEY or not Fernet:
        return None
    try:
        return Fernet(_KEY.encode() if isinstance(_KEY, str) else _KEY)
    except Exception:
        return None


def maybe_encrypt(b: bytes) -> bytes:
    """Encrypt bytes if encryption is configured, otherwise return as-is."""
    f = _fernet()
    return f.encrypt(b) if f else b


def maybe_decrypt(b: bytes) -> bytes:
    """Decrypt bytes if encryption is configured, otherwise return as-is."""
    f = _fernet()
    try:
        return f.decrypt(b) if f else b
    except Exception:
        return b

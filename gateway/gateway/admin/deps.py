"""
Admin authentication dependency - allowlist-based access control.
"""

import os
from fastapi import Depends, HTTPException
from gateway.auth.dependencies import get_current_user


def _parse_allowlist():
    """Parse comma-separated list of allowed admin user IDs from env."""
    raw = os.getenv("ADMIN_ALLOWLIST_USER_IDS", "").strip()
    if not raw:
        return set()
    return {int(x) for x in raw.split(",") if x.strip().isdigit()}


ALLOW = _parse_allowlist()


def require_admin(user_id: int = Depends(get_current_user)) -> int:
    """
    Dependency that requires the authenticated user to be in the admin allowlist.

    Raises:
        HTTPException: 403 if user is not in allowlist

    Returns:
        int: The authenticated admin user ID
    """
    if user_id not in ALLOW:
        raise HTTPException(status_code=403, detail="Admin only")
    return user_id

"""
Magic Link Authentication — M5.2.

Provides passwordless email authentication for web dashboard.
Token stored in Redis with 15-minute TTL.
Email sent via Resend API (or skipped in development).
"""
import os
import secrets
import httpx
import redis

MAGIC_LINK_TTL = 900  # 15 minutes
MAGIC_LINK_PREFIX = "magic_link:"


def _redis():
    """Get Redis connection."""
    url = os.getenv("REDIS_URL")
    if not url:
        return None
    try:
        return redis.from_url(url, decode_responses=True)
    except Exception:
        return None


def generate_magic_token(email: str) -> str:
    """
    Generate a magic link token and store in Redis.

    Args:
        email: User's email address

    Returns:
        The generated token string

    Raises:
        RuntimeError: If Redis is unavailable
    """
    r = _redis()
    if not r:
        raise RuntimeError("Redis unavailable — cannot generate magic link")

    token = secrets.token_urlsafe(32)
    key = f"{MAGIC_LINK_PREFIX}{token}"

    # Store email keyed by token, with TTL
    r.setex(key, MAGIC_LINK_TTL, email)

    return token


def verify_magic_token(token: str) -> str:
    """
    Verify a magic link token and return the associated email.
    Token is consumed (deleted) on successful verification.

    Args:
        token: Magic link token

    Returns:
        Email address associated with the token

    Raises:
        ValueError: If token is invalid or expired
        RuntimeError: If Redis is unavailable
    """
    r = _redis()
    if not r:
        raise RuntimeError("Redis unavailable — cannot verify magic link")

    key = f"{MAGIC_LINK_PREFIX}{token}"
    email = r.get(key)

    if not email:
        raise ValueError("Invalid or expired magic link token")

    # Consume the token (one-time use)
    r.delete(key)

    return email


def send_magic_link_email(email: str, token: str) -> bool:
    """
    Send magic link email via Resend API.

    In development (no RESEND_API_KEY), logs the link instead.

    Args:
        email: Recipient email
        token: Magic link token

    Returns:
        True if sent successfully
    """
    base_url = os.getenv("WEB_DASHBOARD_URL", "https://zia-app.com")
    magic_url = f"{base_url}/auth/callback?token={token}"

    resend_key = os.getenv("RESEND_API_KEY")
    from_email = os.getenv("MAGIC_LINK_FROM_EMAIL", "Zia <noreply@zia-app.com>")

    if not resend_key:
        # Development mode — log instead of sending
        import logging
        logging.getLogger(__name__).info(
            f"[DEV] Magic link for {email}: {magic_url}"
        )
        return True

    try:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": from_email,
                "to": [email],
                "subject": "Sign in to Zia Dashboard",
                "html": _build_email_html(magic_url),
            },
            timeout=10,
        )
        return resp.status_code == 200
    except Exception:
        return False


def _build_email_html(magic_url: str) -> str:
    """Build a simple, clean magic link email."""
    return f"""
    <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 480px; margin: 0 auto; padding: 40px 20px;">
        <h2 style="color: #333; margin-bottom: 8px;">Sign in to Zia</h2>
        <p style="color: #666; font-size: 16px; line-height: 1.5;">
            Click the button below to sign in to your Zia dashboard.
            This link expires in 15 minutes.
        </p>
        <a href="{magic_url}"
           style="display: inline-block; background: #E07B39; color: white; padding: 14px 28px;
                  border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 16px;
                  margin: 20px 0;">
            Sign in to Dashboard
        </a>
        <p style="color: #999; font-size: 13px; margin-top: 24px;">
            If you didn't request this, you can safely ignore this email.
        </p>
    </div>
    """

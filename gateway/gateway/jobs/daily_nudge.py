"""Daily Nudge Job (M7.4).

Evaluates all active users and sends smart, context-aware push notifications.
Designed to run every 30 minutes via scheduler (APScheduler or cron).
"""
from sqlalchemy.orm import Session
from sqlalchemy import text
import logging

from gateway.services.smart_scheduler import SmartScheduler
from gateway.services.push_notifications import (
    NotificationType,
    NotificationPriority,
    DEFAULT_QUIET_START,
    DEFAULT_QUIET_END,
)

logger = logging.getLogger(__name__)


async def run_daily_nudge(db: Session):
    """
    Evaluate all notification-eligible users and send relevant notifications.

    Called every 30 minutes. Each user gets 0-2 notifications max per run,
    subject to daily (2) and weekly (10) caps.
    """
    scheduler = SmartScheduler()
    users = _get_eligible_users(db)

    sent_count = 0
    skipped_count = 0

    for user in users:
        user_id = user["user_id"]

        try:
            # Check quiet hours for this user
            if _is_quiet_hours(user_id, db):
                skipped_count += 1
                continue

            # Evaluate and get notification candidates
            candidates = scheduler.evaluate_user(user_id, db)

            for notification in candidates:
                success = await _send_notification(
                    user_id=user_id,
                    title=notification["title"],
                    body=notification["body"],
                    category=notification["category"],
                    deep_link=notification["deep_link"],
                    notification_type=notification["type"],
                    db=db,
                )
                if success:
                    sent_count += 1

        except Exception as e:
            logger.error(f"Nudge evaluation failed for user {user_id}: {e}")
            continue

    logger.info(f"Daily nudge complete: {sent_count} sent, {skipped_count} skipped (quiet hours)")
    return {"sent": sent_count, "skipped": skipped_count}


def _get_eligible_users(db: Session) -> list[dict]:
    """Get users with device tokens who have been active in the last 30 days."""
    try:
        result = db.execute(
            text("""
                SELECT DISTINCT dt.user_id
                FROM device_tokens dt
                JOIN agent_runs ar ON ar.user_id = dt.user_id
                WHERE ar.created_at > NOW() - INTERVAL '30 days'
                AND dt.is_active = true
            """)
        ).fetchall()
        return [{"user_id": row.user_id} for row in result]
    except Exception as e:
        logger.error(f"Failed to get eligible users: {e}")
        return []


def _is_quiet_hours(user_id: int, db: Session) -> bool:
    """Check if current time falls within user's quiet hours."""
    from datetime import datetime, time

    now = datetime.utcnow().time()

    # Try to get user-specific quiet hours from profile
    try:
        from gateway.store.profile import get_or_create_profile
        profile = get_or_create_profile(user_id, db)
        prefs = profile.get("preferences", {}).get("notifications", {})
        quiet_start_str = prefs.get("quiet_start", "21:30")
        quiet_end_str = prefs.get("quiet_end", "07:00")

        quiet_start = time(*[int(x) for x in quiet_start_str.split(":")])
        quiet_end = time(*[int(x) for x in quiet_end_str.split(":")])
    except Exception:
        quiet_start = DEFAULT_QUIET_START
        quiet_end = DEFAULT_QUIET_END

    # Handle overnight quiet hours (e.g., 21:30 -> 07:00)
    if quiet_start > quiet_end:
        return now >= quiet_start or now <= quiet_end
    else:
        return quiet_start <= now <= quiet_end


async def _send_notification(
    user_id: int,
    title: str,
    body: str,
    category: str,
    deep_link: str,
    notification_type: str,
    db: Session,
) -> bool:
    """Send a push notification and log it."""
    try:
        from gateway.db.models import DeviceToken, NotificationLog

        # Get active device tokens for user
        tokens = db.query(DeviceToken).filter(
            DeviceToken.user_id == user_id,
            DeviceToken.is_active == True,
        ).all()

        if not tokens:
            return False

        # Log the notification
        log = NotificationLog(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            body=body,
            deep_link=deep_link,
        )
        db.add(log)
        db.commit()

        # TODO: Send via APNs/FCM using existing push service
        # For now, log that we would send
        logger.info(f"Smart notification for user {user_id}: [{category}] {title}")

        return True

    except Exception as e:
        logger.error(f"Failed to send notification to user {user_id}: {e}")
        return False

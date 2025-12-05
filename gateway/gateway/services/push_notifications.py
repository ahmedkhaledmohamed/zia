"""Smart Push Notification Service.

Manages push notification scheduling and delivery:
- Device token registration
- Notification generation based on context
- Smart scheduling with quiet hours
- Frequency limiting and batching
- Deep link generation for actions
"""
from datetime import datetime, time, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from enum import Enum
import logging

from gateway.services.time_context import get_time_context
from gateway.store.profile import get_or_create_profile

logger = logging.getLogger(__name__)


class NotificationType(str, Enum):
    DINNER_REMINDER = "dinner_reminder"
    BEDTIME_REMINDER = "bedtime_reminder"
    MORNING_BRIEFING = "morning_briefing"
    EVENING_SUMMARY = "evening_summary"
    GROCERY_REMINDER = "grocery_reminder"
    CHORE_REMINDER = "chore_reminder"
    PROACTIVE_TIP = "proactive_tip"
    WEEKLY_PLANNING = "weekly_planning"


class NotificationPriority(str, Enum):
    HIGH = "high"      # Time-sensitive, bypass some limits
    NORMAL = "normal"  # Standard delivery
    LOW = "low"        # Can be batched or delayed


# Default quiet hours (user can override)
DEFAULT_QUIET_START = time(21, 30)  # 9:30 PM
DEFAULT_QUIET_END = time(7, 0)      # 7:00 AM

# Frequency limits per notification type (per day)
FREQUENCY_LIMITS = {
    NotificationType.DINNER_REMINDER: 1,
    NotificationType.BEDTIME_REMINDER: 1,
    NotificationType.MORNING_BRIEFING: 1,
    NotificationType.EVENING_SUMMARY: 1,
    NotificationType.GROCERY_REMINDER: 1,
    NotificationType.CHORE_REMINDER: 2,
    NotificationType.PROACTIVE_TIP: 2,
    NotificationType.WEEKLY_PLANNING: 1,
}


async def register_device_token(
    db: Session,
    user_id: int,
    device_token: str,
    platform: str = "ios",
    app_version: Optional[str] = None,
) -> bool:
    """
    Register or update a device push token.

    Args:
        db: Database session
        user_id: User ID
        device_token: APNs or FCM token
        platform: "ios" or "android"
        app_version: App version string

    Returns:
        True if successful
    """
    try:
        from gateway.db.models import DeviceToken

        # Check if token exists
        existing = db.query(DeviceToken).filter(
            DeviceToken.device_token == device_token
        ).first()

        if existing:
            # Update existing token
            existing.user_id = user_id
            existing.platform = platform
            existing.app_version = app_version
            existing.updated_at = datetime.utcnow()
            existing.is_active = True
        else:
            # Create new token
            token = DeviceToken(
                user_id=user_id,
                device_token=device_token,
                platform=platform,
                app_version=app_version,
                is_active=True,
            )
            db.add(token)

        db.commit()
        return True

    except Exception as e:
        logger.error(f"Failed to register device token: {e}")
        db.rollback()
        return False


async def unregister_device_token(
    db: Session,
    device_token: str,
) -> bool:
    """Mark a device token as inactive."""
    try:
        from gateway.db.models import DeviceToken

        token = db.query(DeviceToken).filter(
            DeviceToken.device_token == device_token
        ).first()

        if token:
            token.is_active = False
            token.updated_at = datetime.utcnow()
            db.commit()

        return True

    except Exception as e:
        logger.error(f"Failed to unregister device token: {e}")
        return False


def get_user_device_tokens(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Get all active device tokens for a user."""
    try:
        from gateway.db.models import DeviceToken

        tokens = db.query(DeviceToken).filter(
            DeviceToken.user_id == user_id,
            DeviceToken.is_active == True,
        ).all()

        return [
            {
                "token": t.device_token,
                "platform": t.platform,
                "app_version": t.app_version,
            }
            for t in tokens
        ]

    except Exception as e:
        logger.error(f"Failed to get device tokens: {e}")
        return []


def generate_scheduled_notifications(
    db: Session,
    user_id: int,
) -> List[Dict[str, Any]]:
    """
    Generate notifications that should be scheduled for a user.

    Called periodically to determine what notifications to queue.
    Returns list of notification specs with scheduled times.
    """
    notifications = []

    try:
        profile = get_or_create_profile(user_id) or {}
        preferences = profile.get("preferences", {})
        schedule = profile.get("schedule", {})
        notification_prefs = preferences.get("notifications", {})

        # Check if notifications are enabled
        if not notification_prefs.get("enabled", True):
            return []

        user_tz = preferences.get("timezone", "America/New_York")
        time_ctx = get_time_context(user_timezone=user_tz, user_schedule=schedule)

        # Get user's quiet hours
        quiet_start = _parse_time(notification_prefs.get("quiet_start"), DEFAULT_QUIET_START)
        quiet_end = _parse_time(notification_prefs.get("quiet_end"), DEFAULT_QUIET_END)

        # Generate contextual notifications

        # 1. Morning Briefing
        if notification_prefs.get("morning_briefing", True):
            briefing_time = _parse_time(
                notification_prefs.get("morning_briefing_time"),
                time(7, 30)
            )
            notifications.append({
                "type": NotificationType.MORNING_BRIEFING,
                "scheduled_time": _next_occurrence(briefing_time, user_tz),
                "title": "Good morning! ☀️",
                "body": "Here's your family's day at a glance",
                "deep_link": "parenting://home?section=briefing",
                "priority": NotificationPriority.NORMAL,
                "data": {"type": "morning_briefing"},
            })

        # 2. Dinner Prep Reminder
        if notification_prefs.get("dinner_reminder", True):
            dinner_time = _parse_time(
                notification_prefs.get("dinner_reminder_time"),
                time(16, 30)  # 4:30 PM default
            )

            # Check if user has a meal plan
            from gateway.store.artifacts import list_artifacts
            artifacts = list_artifacts(db, user_id, artifact_type="meal_plan", limit=1)
            has_meal_plan = len(artifacts) > 0

            if has_meal_plan:
                body = "Time to start dinner prep! Check today's meal."
            else:
                body = "No dinner plan yet. Want quick ideas?"

            notifications.append({
                "type": NotificationType.DINNER_REMINDER,
                "scheduled_time": _next_occurrence(dinner_time, user_tz),
                "title": "Dinner time approaching 🍽️",
                "body": body,
                "deep_link": "parenting://meals" if has_meal_plan else "parenting://chat?prompt=Quick%20dinner%20ideas",
                "priority": NotificationPriority.NORMAL,
                "data": {"type": "dinner_reminder", "has_meal_plan": has_meal_plan},
            })

        # 3. Bedtime Reminder
        if notification_prefs.get("bedtime_reminder", True):
            bedtime_config = schedule.get("bedtime", {})
            target_bedtime = bedtime_config.get("weekday", "20:00")
            wind_down = bedtime_config.get("wind_down_minutes", 30)

            # Parse bedtime and calculate reminder time
            try:
                bt_parts = target_bedtime.replace(" PM", "").replace(" AM", "").split(":")
                bt_hour = int(bt_parts[0])
                bt_minute = int(bt_parts[1]) if len(bt_parts) > 1 else 0
                if "PM" in target_bedtime.upper() and bt_hour < 12:
                    bt_hour += 12

                reminder_minutes = bt_hour * 60 + bt_minute - wind_down
                reminder_time = time(reminder_minutes // 60, reminder_minutes % 60)

                # Check if user has a routine
                from gateway.store.artifacts import list_artifacts
                routines = list_artifacts(db, user_id, artifact_type="bedtime_routine", limit=1)
                has_routine = len(routines) > 0

                notifications.append({
                    "type": NotificationType.BEDTIME_REMINDER,
                    "scheduled_time": _next_occurrence(reminder_time, user_tz),
                    "title": "Bedtime routine time 🌙",
                    "body": f"{wind_down} minutes until bedtime. Time to wind down!",
                    "deep_link": "parenting://routines/run" if has_routine else "parenting://routines",
                    "priority": NotificationPriority.HIGH,
                    "data": {"type": "bedtime_reminder", "has_routine": has_routine},
                })
            except (ValueError, TypeError):
                pass

        # 4. Evening Summary (optional)
        if notification_prefs.get("evening_summary", False):
            summary_time = _parse_time(
                notification_prefs.get("evening_summary_time"),
                time(20, 0)  # 8 PM default
            )
            notifications.append({
                "type": NotificationType.EVENING_SUMMARY,
                "scheduled_time": _next_occurrence(summary_time, user_tz),
                "title": "Today's wrap-up 📝",
                "body": "Quick look at what got done and what's ahead",
                "deep_link": "parenting://home?section=summary",
                "priority": NotificationPriority.LOW,
                "data": {"type": "evening_summary"},
            })

        # 5. Weekly Planning (Sunday evening)
        if notification_prefs.get("weekly_planning", True):
            day_of_week = time_ctx.get("current", {}).get("day_of_week", "")
            if day_of_week == "Sunday":
                planning_time = time(18, 0)  # 6 PM Sunday
                notifications.append({
                    "type": NotificationType.WEEKLY_PLANNING,
                    "scheduled_time": _next_occurrence(planning_time, user_tz),
                    "title": "Plan the week ahead 📅",
                    "body": "Set up meals, routines, and chores for a smooth week",
                    "deep_link": "parenting://chat?prompt=Help%20me%20plan%20the%20week",
                    "priority": NotificationPriority.NORMAL,
                    "data": {"type": "weekly_planning"},
                })

        # Filter out notifications in quiet hours (unless high priority)
        notifications = [
            n for n in notifications
            if n["priority"] == NotificationPriority.HIGH or
               not _is_in_quiet_hours(n["scheduled_time"], quiet_start, quiet_end, user_tz)
        ]

        return notifications

    except Exception as e:
        logger.error(f"Failed to generate notifications for user {user_id}: {e}")
        return []


def generate_instant_notification(
    db: Session,
    user_id: int,
    notification_type: NotificationType,
    custom_data: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Generate an instant notification based on current context.

    Used for triggered notifications (e.g., artifact saved, goal completed).
    """
    templates = {
        NotificationType.GROCERY_REMINDER: {
            "title": "Don't forget your groceries! 🛒",
            "body": "You have items on your shopping list",
            "deep_link": "parenting://grocery",
        },
        NotificationType.CHORE_REMINDER: {
            "title": "Chore time! ✨",
            "body": custom_data.get("chore_name", "Time to tackle a task") if custom_data else "Time to tackle a task",
            "deep_link": "parenting://chores",
        },
        NotificationType.PROACTIVE_TIP: {
            "title": custom_data.get("title", "Tip for you") if custom_data else "Tip for you",
            "body": custom_data.get("body", "Check out this helpful suggestion") if custom_data else "Check out this helpful suggestion",
            "deep_link": custom_data.get("deep_link", "parenting://home") if custom_data else "parenting://home",
        },
    }

    template = templates.get(notification_type)
    if not template:
        return None

    return {
        "type": notification_type,
        "scheduled_time": datetime.utcnow().isoformat(),
        "title": template["title"],
        "body": template["body"],
        "deep_link": template["deep_link"],
        "priority": NotificationPriority.NORMAL,
        "data": {"type": notification_type.value, **(custom_data or {})},
    }


async def send_push_notification(
    device_token: str,
    platform: str,
    notification: Dict[str, Any],
) -> bool:
    """
    Send a push notification to a device.

    Uses APNs for iOS, FCM for Android.
    """
    try:
        if platform == "ios":
            return await _send_apns(device_token, notification)
        elif platform == "android":
            return await _send_fcm(device_token, notification)
        else:
            logger.warning(f"Unknown platform: {platform}")
            return False

    except Exception as e:
        logger.error(f"Failed to send push notification: {e}")
        return False


async def _send_apns(device_token: str, notification: Dict[str, Any]) -> bool:
    """Send notification via Apple Push Notification Service."""
    # For production, use a proper APNs library like aioapns
    # This is a placeholder showing the structure

    apns_payload = {
        "aps": {
            "alert": {
                "title": notification["title"],
                "body": notification["body"],
            },
            "sound": "default",
            "badge": 1,
            "mutable-content": 1,
            "category": notification.get("data", {}).get("type", "general"),
        },
        "deep_link": notification.get("deep_link"),
        "data": notification.get("data", {}),
    }

    # In production:
    # async with aioapns.APNs(...) as apns:
    #     await apns.send_notification(device_token, apns_payload)

    logger.info(f"Would send APNs notification to {device_token[:20]}...: {notification['title']}")
    return True


async def _send_fcm(device_token: str, notification: Dict[str, Any]) -> bool:
    """Send notification via Firebase Cloud Messaging."""
    # Placeholder for FCM integration
    logger.info(f"Would send FCM notification to {device_token[:20]}...: {notification['title']}")
    return True


def _parse_time(time_str: Optional[str], default: time) -> time:
    """Parse time string to time object."""
    if not time_str:
        return default

    try:
        parts = time_str.replace(" PM", "").replace(" AM", "").split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0

        if "PM" in str(time_str).upper() and hour < 12:
            hour += 12
        elif "AM" in str(time_str).upper() and hour == 12:
            hour = 0

        return time(hour, minute)
    except (ValueError, TypeError):
        return default


def _next_occurrence(target_time: time, timezone: str) -> str:
    """Get the next occurrence of a time (today or tomorrow)."""
    from zoneinfo import ZoneInfo

    try:
        tz = ZoneInfo(timezone)
    except Exception:
        tz = ZoneInfo("America/New_York")

    now = datetime.now(tz)
    today_target = datetime.combine(now.date(), target_time, tzinfo=tz)

    if today_target > now:
        return today_target.isoformat()
    else:
        # Tomorrow
        tomorrow = now.date() + timedelta(days=1)
        return datetime.combine(tomorrow, target_time, tzinfo=tz).isoformat()


def _is_in_quiet_hours(
    scheduled_time: str,
    quiet_start: time,
    quiet_end: time,
    timezone: str,
) -> bool:
    """Check if a scheduled time falls within quiet hours."""
    from zoneinfo import ZoneInfo

    try:
        try:
            tz = ZoneInfo(timezone)
        except Exception:
            tz = ZoneInfo("America/New_York")

        dt = datetime.fromisoformat(scheduled_time)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=tz)

        scheduled_time_only = dt.time()

        # Handle overnight quiet hours (e.g., 9:30 PM to 7:00 AM)
        if quiet_start > quiet_end:
            # Overnight: quiet if after start OR before end
            return scheduled_time_only >= quiet_start or scheduled_time_only <= quiet_end
        else:
            # Same day: quiet if between start and end
            return quiet_start <= scheduled_time_only <= quiet_end

    except Exception:
        return False


async def record_notification_sent(
    db: Session,
    user_id: int,
    notification_type: NotificationType,
    notification_id: str,
) -> None:
    """Record that a notification was sent (for frequency limiting)."""
    try:
        from gateway.db.models import NotificationLog

        log = NotificationLog(
            user_id=user_id,
            notification_type=notification_type.value,
            notification_id=notification_id,
            sent_at=datetime.utcnow(),
        )
        db.add(log)
        db.commit()

    except Exception as e:
        logger.error(f"Failed to record notification: {e}")


def check_frequency_limit(
    db: Session,
    user_id: int,
    notification_type: NotificationType,
) -> bool:
    """
    Check if user has exceeded frequency limit for this notification type.

    Returns True if notification can be sent, False if limit exceeded.
    """
    try:
        from gateway.db.models import NotificationLog

        limit = FREQUENCY_LIMITS.get(notification_type, 1)
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        count = db.query(NotificationLog).filter(
            NotificationLog.user_id == user_id,
            NotificationLog.notification_type == notification_type.value,
            NotificationLog.sent_at >= today_start,
        ).count()

        return count < limit

    except Exception as e:
        logger.error(f"Failed to check frequency limit: {e}")
        return True  # Allow on error

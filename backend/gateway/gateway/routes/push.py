"""
Push Notifications API Routes

Endpoints for managing device push tokens and notification preferences.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from pydantic import BaseModel

from gateway.auth.dependencies import get_current_user
from gateway.db.session import SessionLocal
from gateway.services.push_notifications import (
    register_device_token,
    unregister_device_token,
    get_user_device_tokens,
    generate_scheduled_notifications,
    NotificationType,
)

router = APIRouter(prefix="/push", tags=["push"])


def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Request/Response Models

class RegisterTokenRequest(BaseModel):
    """Request to register a device push token."""
    device_token: str
    platform: str = "ios"
    app_version: Optional[str] = None


class RegisterTokenResponse(BaseModel):
    """Response from token registration."""
    success: bool
    message: str


class UnregisterTokenRequest(BaseModel):
    """Request to unregister a device push token."""
    device_token: str


class DeviceTokenInfo(BaseModel):
    """Info about a registered device token."""
    token: str
    platform: str
    app_version: Optional[str]


class DeviceTokensResponse(BaseModel):
    """Response with user's device tokens."""
    tokens: List[DeviceTokenInfo]


class ScheduledNotification(BaseModel):
    """A scheduled notification."""
    type: str
    scheduled_time: str
    title: str
    body: str
    deep_link: str
    priority: str
    data: dict


class ScheduledNotificationsResponse(BaseModel):
    """Response with scheduled notifications."""
    notifications: List[ScheduledNotification]


class NotificationPreferencesRequest(BaseModel):
    """Request to update notification preferences."""
    enabled: Optional[bool] = None
    morning_briefing: Optional[bool] = None
    morning_briefing_time: Optional[str] = None
    dinner_reminder: Optional[bool] = None
    dinner_reminder_time: Optional[str] = None
    bedtime_reminder: Optional[bool] = None
    evening_summary: Optional[bool] = None
    evening_summary_time: Optional[str] = None
    weekly_planning: Optional[bool] = None
    quiet_start: Optional[str] = None
    quiet_end: Optional[str] = None


class NotificationPreferencesResponse(BaseModel):
    """Response with notification preferences."""
    enabled: bool
    morning_briefing: bool
    morning_briefing_time: Optional[str]
    dinner_reminder: bool
    dinner_reminder_time: Optional[str]
    bedtime_reminder: bool
    evening_summary: bool
    evening_summary_time: Optional[str]
    weekly_planning: bool
    quiet_start: str
    quiet_end: str


# Endpoints

@router.post("/register", response_model=RegisterTokenResponse)
async def register_token(
    request: RegisterTokenRequest,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Register a device push notification token.

    Called by the iOS app after receiving the APNs token.
    The token is associated with the authenticated user.
    """
    success = await register_device_token(
        db=db,
        user_id=user_id,
        device_token=request.device_token,
        platform=request.platform,
        app_version=request.app_version,
    )

    if success:
        return RegisterTokenResponse(
            success=True,
            message="Device token registered successfully"
        )
    else:
        raise HTTPException(
            status_code=500,
            detail="Failed to register device token"
        )


@router.post("/unregister", response_model=RegisterTokenResponse)
async def unregister_token(
    request: UnregisterTokenRequest,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Unregister a device push notification token.

    Called when the user logs out or disables notifications.
    """
    success = await unregister_device_token(
        db=db,
        device_token=request.device_token,
    )

    return RegisterTokenResponse(
        success=True,
        message="Device token unregistered"
    )


@router.get("/tokens", response_model=DeviceTokensResponse)
async def get_tokens(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Get all registered device tokens for the authenticated user.
    """
    tokens = get_user_device_tokens(db, user_id)

    return DeviceTokensResponse(
        tokens=[DeviceTokenInfo(**t) for t in tokens]
    )


@router.get("/scheduled", response_model=ScheduledNotificationsResponse)
async def get_scheduled_notifications(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Get scheduled notifications for the authenticated user.

    Returns notifications that would be sent based on current context.
    Useful for debugging and previewing notification schedule.
    """
    notifications = generate_scheduled_notifications(db, user_id)

    return ScheduledNotificationsResponse(
        notifications=[
            ScheduledNotification(
                type=n["type"].value if hasattr(n["type"], "value") else n["type"],
                scheduled_time=n["scheduled_time"],
                title=n["title"],
                body=n["body"],
                deep_link=n["deep_link"],
                priority=n["priority"].value if hasattr(n["priority"], "value") else n["priority"],
                data=n["data"],
            )
            for n in notifications
        ]
    )


@router.get("/preferences", response_model=NotificationPreferencesResponse)
async def get_notification_preferences(
    user_id: int = Depends(get_current_user),
):
    """
    Get notification preferences for the authenticated user.
    """
    from gateway.store.profile import get_or_create_profile

    profile = get_or_create_profile(user_id) or {}
    preferences = profile.get("preferences", {})
    notification_prefs = preferences.get("notifications", {})

    return NotificationPreferencesResponse(
        enabled=notification_prefs.get("enabled", True),
        morning_briefing=notification_prefs.get("morning_briefing", True),
        morning_briefing_time=notification_prefs.get("morning_briefing_time"),
        dinner_reminder=notification_prefs.get("dinner_reminder", True),
        dinner_reminder_time=notification_prefs.get("dinner_reminder_time"),
        bedtime_reminder=notification_prefs.get("bedtime_reminder", True),
        evening_summary=notification_prefs.get("evening_summary", False),
        evening_summary_time=notification_prefs.get("evening_summary_time"),
        weekly_planning=notification_prefs.get("weekly_planning", True),
        quiet_start=notification_prefs.get("quiet_start", "21:30"),
        quiet_end=notification_prefs.get("quiet_end", "07:00"),
    )


@router.patch("/preferences", response_model=NotificationPreferencesResponse)
async def update_notification_preferences(
    request: NotificationPreferencesRequest,
    user_id: int = Depends(get_current_user),
):
    """
    Update notification preferences for the authenticated user.

    Only the fields provided in the request will be updated.
    """
    from gateway.store.profile import get_or_create_profile, update_profile

    profile = get_or_create_profile(user_id) or {}
    preferences = profile.get("preferences", {})
    notification_prefs = preferences.get("notifications", {})

    # Update only provided fields
    updates = request.dict(exclude_unset=True)
    for key, value in updates.items():
        notification_prefs[key] = value

    preferences["notifications"] = notification_prefs

    update_profile(user_id, {"preferences": preferences})

    return NotificationPreferencesResponse(
        enabled=notification_prefs.get("enabled", True),
        morning_briefing=notification_prefs.get("morning_briefing", True),
        morning_briefing_time=notification_prefs.get("morning_briefing_time"),
        dinner_reminder=notification_prefs.get("dinner_reminder", True),
        dinner_reminder_time=notification_prefs.get("dinner_reminder_time"),
        bedtime_reminder=notification_prefs.get("bedtime_reminder", True),
        evening_summary=notification_prefs.get("evening_summary", False),
        evening_summary_time=notification_prefs.get("evening_summary_time"),
        weekly_planning=notification_prefs.get("weekly_planning", True),
        quiet_start=notification_prefs.get("quiet_start", "21:30"),
        quiet_end=notification_prefs.get("quiet_end", "07:00"),
    )

"""Calendar Sync API — M4.3 Cross-Domain Intelligence.

Endpoint for iOS to sync calendar events (from EventKit) to the backend.
Events are stored as kg_schedule memories in the knowledge graph for
cross-domain context (e.g., "soccer Thursday → quick dinner").
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Optional

from gateway.auth.dependencies import get_current_user
from gateway.store.profile import upsert_memory

router = APIRouter(prefix="/calendar", tags=["calendar"])


class CalendarEvent(BaseModel):
    """A calendar event synced from iOS EventKit."""
    title: str
    start: str  # ISO 8601 datetime
    end: Optional[str] = None
    recurring: bool = False
    location: Optional[str] = None


class CalendarSyncRequest(BaseModel):
    """Request to sync calendar events."""
    events: List[CalendarEvent]


class CalendarSyncResponse(BaseModel):
    """Response from calendar sync."""
    synced: int
    message: str


# Activity keywords that have scheduling implications
ACTIVITY_KEYWORDS = {
    "soccer", "practice", "game", "class", "lesson",
    "swim", "dance", "gymnastics", "karate", "baseball",
    "basketball", "football", "hockey", "tennis", "tutoring",
}

GUEST_KEYWORDS = {"guest", "dinner party", "visitors", "company", "hosting"}


def _detect_implication(title: str) -> str:
    """Detect the scheduling implication of an event."""
    title_lower = title.lower()

    for kw in ACTIVITY_KEYWORDS:
        if kw in title_lower:
            return "quick_dinner"

    for kw in GUEST_KEYWORDS:
        if kw in title_lower:
            return "larger_meal"

    if "birthday" in title_lower:
        return "special_occasion"

    return ""


@router.post("/sync", response_model=CalendarSyncResponse)
async def sync_calendar(
    request: CalendarSyncRequest,
    user_id: int = Depends(get_current_user),
):
    """
    Sync calendar events from iOS to backend.

    Events are stored as kg_schedule memories in the knowledge graph
    so they can be used for cross-domain context in agent prompts.
    """
    synced = 0

    for event in request.events:
        # Generate a dedup key from title + date
        date_part = event.start[:10] if event.start else "unknown"
        key_slug = event.title.lower().replace(" ", "_")[:50]
        full_key = f"calendar/{key_slug}_{date_part}"

        implication = _detect_implication(event.title)

        value = {
            "subject": event.title,
            "predicate": "scheduled",
            "object": event.start,
            "category": "schedule",
            "title": event.title,
            "start": event.start,
            "end": event.end,
            "recurring": event.recurring,
            "implication": implication,
            "source": "calendar_sync",
        }

        # Use shorter TTL for one-off events, longer for recurring
        ttl = 90 if event.recurring else 14

        try:
            upsert_memory(
                user_id=user_id,
                kind="kg_schedule",
                key=full_key,
                value=value,
                ttl_days=ttl,
            )
            synced += 1
        except Exception:
            pass  # Don't fail on individual event errors

    return CalendarSyncResponse(
        synced=synced,
        message=f"Synced {synced} of {len(request.events)} calendar events",
    )

"""
Proactive Suggestions Engine - Step 45 + Step 3 Enhancements

Generates intelligent, contextual suggestions BEFORE the user asks.
Surfaces relevant actions based on:
- Time of day and day type
- User profile and preferences
- Existing artifacts (meal plans, routines, chores)
- Historical patterns and memories
- Dismissed suggestions are filtered out for 7 days
"""

import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Set
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session
from sqlalchemy import text

from gateway.services.time_context import get_time_context
from gateway.store.profile import get_or_create_profile, query_memories
from gateway.store.artifacts import list_artifacts


# Suggestion types with icons and colors
SUGGESTION_TYPES = {
    "meal_plan": {
        "icon": "fork.knife",
        "color": "#10B981",  # Green
        "action_label": "Plan Meals",
    },
    "bedtime_routine": {
        "icon": "moon.stars.fill",
        "color": "#8B5CF6",  # Purple
        "action_label": "Start Routine",
    },
    "morning_routine": {
        "icon": "sun.horizon.fill",
        "color": "#F59E0B",  # Amber
        "action_label": "Morning Prep",
    },
    "chores": {
        "icon": "checkmark.circle.fill",
        "color": "#3B82F6",  # Blue
        "action_label": "View Chores",
    },
    "grocery_list": {
        "icon": "cart.fill",
        "color": "#EC4899",  # Pink
        "action_label": "Go Shopping",
    },
    "weekly_reset": {
        "icon": "calendar.badge.clock",
        "color": "#6366F1",  # Indigo
        "action_label": "Plan Week",
    },
    "pantry_check": {
        "icon": "refrigerator.fill",
        "color": "#14B8A6",  # Teal
        "action_label": "Check Pantry",
    },
}


def get_dismissed_suggestions(db: Session, user_id: int) -> Set[str]:
    """
    Get IDs of suggestions the user has dismissed in the last 7 days.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        Set of dismissed suggestion IDs
    """
    try:
        result = db.execute(
            text("""
                SELECT suggestion_id FROM dismissed_suggestions
                WHERE user_id = :user_id
                AND dismissed_at > NOW() - INTERVAL '7 days'
            """),
            {"user_id": user_id}
        ).fetchall()
        return {row[0] for row in result}
    except Exception:
        return set()


def dismiss_suggestion(db: Session, user_id: int, suggestion_id: str) -> bool:
    """
    Record that a user dismissed a suggestion.

    Args:
        db: Database session
        user_id: User ID
        suggestion_id: ID of the suggestion to dismiss

    Returns:
        True if successful, False otherwise
    """
    try:
        db.execute(
            text("""
                INSERT INTO dismissed_suggestions (user_id, suggestion_id, dismissed_at)
                VALUES (:user_id, :suggestion_id, NOW())
                ON CONFLICT ON CONSTRAINT uq_user_suggestion
                DO UPDATE SET dismissed_at = NOW()
            """),
            {"user_id": user_id, "suggestion_id": suggestion_id}
        )
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        return False


def accept_suggestion(db: Session, user_id: int, suggestion_id: str) -> bool:
    """
    Record that a user accepted a suggestion.
    This is used for analytics and improving future suggestions.

    Args:
        db: Database session
        user_id: User ID
        suggestion_id: ID of the accepted suggestion

    Returns:
        True if successful
    """
    # For now, just log the acceptance
    # In the future, this could feed into a learning system
    return True


def generate_suggestions(
    user_id: int,
    timezone: Optional[str] = None,
    limit: int = 3,
    db: Optional[Session] = None,
) -> List[Dict[str, Any]]:
    """
    Generate proactive suggestions for a user based on context.

    Args:
        user_id: User ID to generate suggestions for
        timezone: User's timezone (defaults to America/New_York)
        limit: Maximum number of suggestions to return

    Returns:
        List of suggestion dictionaries with:
        - type: str (meal_plan, bedtime_routine, etc.)
        - title: str (short heading)
        - description: str (contextual explanation)
        - icon: str (SF Symbol name)
        - color: str (hex color)
        - action_label: str (button text)
        - deep_link: str (navigation path)
        - priority: int (1-10, higher = more urgent)
        - context: dict (additional data for the action)
    """
    suggestions = []

    # Get user profile and preferences
    profile = get_or_create_profile(user_id)
    household = profile.get("household") or {}
    schedule = profile.get("schedule") or {}
    preferences = profile.get("preferences") or {}

    # Use profile timezone if available
    user_tz = timezone or preferences.get("timezone") or "America/New_York"

    # Get time context
    time_ctx = get_time_context(user_tz)
    time_of_day = time_ctx.get("time_of_day", {})
    day_type = time_ctx.get("day_type", {})
    user_schedule = time_ctx.get("user_schedule", {})

    current_hour = time_of_day.get("hour", 12)
    is_weekend = day_type.get("is_weekend", False)
    is_holiday = day_type.get("is_holiday", False)
    day_of_week = day_type.get("day_of_week", "Monday")

    # Get recent artifacts to understand what user has already
    recent_meals = list_artifacts(user_id=user_id, artifact_type="meal_plan", limit=5)
    recent_routines = list_artifacts(user_id=user_id, artifact_type="bedtime_routine", limit=5)
    recent_chores = list_artifacts(user_id=user_id, artifact_type="chore_schedule", limit=5)

    # Get memories for personalization
    try:
        memories = query_memories(user_id, limit=20)
    except Exception:
        memories = []

    # Extract kids info for age-appropriate suggestions
    kids = household.get("kids") or []
    has_kids = len(kids) > 0
    youngest_age = min([k.get("age_years", 10) for k in kids]) if kids else None

    # ===== TIME-BASED SUGGESTION RULES =====

    # MORNING (5am - 11am)
    if 5 <= current_hour < 11:
        # Morning routine suggestion
        if has_kids and youngest_age and youngest_age < 12:
            suggestions.append(_create_suggestion(
                type="morning_routine",
                title="Morning Routine Ready",
                description=f"Start the day smoothly with a morning routine for your family.",
                priority=8 if current_hour < 8 else 5,
                deep_link="routines",
                context={"routine_type": "morning", "prompt": "Help me with a morning routine for today"},
            ))

        # Breakfast/meal planning if no recent meal plan
        if not _has_recent_artifact(recent_meals, days=3):
            suggestions.append(_create_suggestion(
                type="meal_plan",
                title="Plan This Week's Meals",
                description="No recent meal plan found. Let's plan some delicious family dinners!",
                priority=6,
                deep_link="meals",
                context={"prompt": "Plan dinners for this week"},
            ))

    # MIDDAY (11am - 3pm)
    elif 11 <= current_hour < 15:
        # Weekend = chore time
        if is_weekend:
            if not _has_recent_artifact(recent_chores, days=7):
                suggestions.append(_create_suggestion(
                    type="chores",
                    title="Weekend Chore Time",
                    description="Perfect time to tackle some household tasks as a family!",
                    priority=7,
                    deep_link="chores",
                    context={"prompt": "Help us plan weekend chores"},
                ))

        # Grocery planning before weekend
        if day_of_week in ["Thursday", "Friday"]:
            suggestions.append(_create_suggestion(
                type="grocery_list",
                title="Weekend Grocery Prep",
                description="Plan your grocery run before the weekend rush!",
                priority=6,
                deep_link="groceries",
                context={"prompt": "Help me create a grocery list"},
            ))

    # AFTERNOON (3pm - 6pm)
    elif 15 <= current_hour < 18:
        # After school = homework/activity time
        if not is_weekend and has_kids:
            suggestions.append(_create_suggestion(
                type="chores",
                title="After-School Tasks",
                description="Quick tidying before dinner - get the kids involved!",
                priority=5,
                deep_link="chores",
                context={"prompt": "Quick after-school tidy-up tasks for kids"},
            ))

        # Dinner planning if no meal plan
        if not _has_recent_artifact(recent_meals, days=2):
            suggestions.append(_create_suggestion(
                type="meal_plan",
                title="What's for Dinner?",
                description="Plan tonight's dinner while you have a moment.",
                priority=8,
                deep_link="meals",
                context={"prompt": "Quick dinner ideas for tonight"},
            ))

    # EVENING (6pm - 9pm)
    elif 18 <= current_hour < 21:
        # Bedtime routine - high priority for families with young kids
        bedtime_prefs = schedule.get("bedtime") or {}
        weekday_bedtime = bedtime_prefs.get("weekday")
        weekend_bedtime = bedtime_prefs.get("weekend")
        target_bedtime = weekend_bedtime if is_weekend else weekday_bedtime

        if has_kids and youngest_age and youngest_age < 10:
            # Calculate urgency based on bedtime
            bedtime_priority = 9 if current_hour >= 19 else 6

            suggestions.append(_create_suggestion(
                type="bedtime_routine",
                title="Bedtime Routine",
                description=f"Time to start winding down for a peaceful night's sleep.",
                priority=bedtime_priority,
                deep_link="routines",
                context={
                    "routine_type": "bedtime",
                    "prompt": "Help with tonight's bedtime routine",
                    "target_bedtime": target_bedtime,
                },
            ))

    # NIGHT (9pm - 5am)
    else:
        # Planning for tomorrow
        if 21 <= current_hour < 23:
            suggestions.append(_create_suggestion(
                type="weekly_reset",
                title="Plan Tomorrow",
                description="Quick prep for a smooth morning tomorrow.",
                priority=4,
                deep_link="chat",
                context={"prompt": "Help me prepare for tomorrow morning"},
            ))

    # ===== DAY-OF-WEEK RULES =====

    # Sunday = weekly planning
    if day_of_week == "Sunday" and 9 <= current_hour < 18:
        suggestions.append(_create_suggestion(
            type="weekly_reset",
            title="Weekly Family Planning",
            description="Plan meals, routines, and activities for the week ahead.",
            priority=8,
            deep_link="chat",
            context={"prompt": "Help me plan the week ahead for our family"},
        ))

    # Monday morning = fresh start
    if day_of_week == "Monday" and 6 <= current_hour < 10:
        if not _has_recent_artifact(recent_meals, days=1):
            suggestions.append(_create_suggestion(
                type="meal_plan",
                title="Monday Meal Planning",
                description="Start the week with a solid meal plan!",
                priority=7,
                deep_link="meals",
                context={"prompt": "Plan healthy weeknight dinners"},
            ))

    # ===== ARTIFACT-BASED RULES =====

    # Pantry check if no recent grocery activity
    if not _has_recent_artifact(recent_meals, days=5):
        suggestions.append(_create_suggestion(
            type="pantry_check",
            title="Pantry Inventory",
            description="Check what you have before planning meals.",
            priority=3,
            deep_link="pantry",
            context={"prompt": "Help me organize my pantry"},
        ))

    # ===== MEMORY-BASED PERSONALIZATION =====

    # Check for dietary preferences/restrictions
    dietary_memories = [m for m in memories if "dietary" in str(m.get("value", {})).lower()]
    if dietary_memories and not _has_recent_artifact(recent_meals, days=3):
        suggestions.append(_create_suggestion(
            type="meal_plan",
            title="Personalized Meal Ideas",
            description="Get meal suggestions based on your family's preferences.",
            priority=6,
            deep_link="meals",
            context={"prompt": "Suggest meals based on our preferences"},
        ))

    # Sort by priority (highest first) and limit
    suggestions.sort(key=lambda x: x["priority"], reverse=True)

    # Remove duplicates by type, keeping highest priority
    seen_types = set()
    unique_suggestions = []
    for s in suggestions:
        if s["type"] not in seen_types:
            seen_types.add(s["type"])
            unique_suggestions.append(s)

    # Filter out dismissed suggestions (if db session provided)
    if db:
        dismissed = get_dismissed_suggestions(db, user_id)
        unique_suggestions = [s for s in unique_suggestions if s["id"] not in dismissed]

    return unique_suggestions[:limit]


def _create_suggestion(
    type: str,
    title: str,
    description: str,
    priority: int,
    deep_link: str,
    context: Optional[Dict[str, Any]] = None,
    suggestion_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create a suggestion dictionary with all required fields.
    """
    type_info = SUGGESTION_TYPES.get(type, SUGGESTION_TYPES["meal_plan"])

    # Generate a stable ID if not provided
    # Use type + date to create suggestions that are unique per day
    now = datetime.now()
    if not suggestion_id:
        suggestion_id = f"{type}_{now.strftime('%Y%m%d')}"

    return {
        "id": suggestion_id,
        "type": type,
        "title": title,
        "description": description,
        "icon": type_info["icon"],
        "color": type_info["color"],
        "action_label": type_info["action_label"],
        "deep_link": deep_link,
        "priority": priority,
        "context": context or {},
    }


def _has_recent_artifact(artifacts: List[Dict], days: int = 3) -> bool:
    """
    Check if there's an artifact within the specified number of days.
    """
    if not artifacts:
        return False

    cutoff = datetime.now() - timedelta(days=days)

    for artifact in artifacts:
        created_at = artifact.get("created_at")
        if created_at:
            # Handle both string and datetime
            if isinstance(created_at, str):
                try:
                    created_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    if created_dt.replace(tzinfo=None) > cutoff:
                        return True
                except ValueError:
                    continue
            elif isinstance(created_at, datetime):
                if created_at.replace(tzinfo=None) > cutoff:
                    return True

    return False


def get_suggestion_for_mode(
    mode: str,
    user_id: int,
    timezone: Optional[str] = None,
    db: Optional[Session] = None,
) -> Optional[Dict[str, Any]]:
    """
    Get a single targeted suggestion for a specific mode.

    Args:
        mode: The mode (meals, routines, chores, etc.)
        user_id: User ID
        timezone: User's timezone
        db: Database session (optional, for filtering dismissed)

    Returns:
        A single suggestion or None
    """
    # Map modes to suggestion types
    mode_to_type = {
        "meals": "meal_plan",
        "routines": "bedtime_routine",
        "chores": "chores",
        "groceries": "grocery_list",
    }

    target_type = mode_to_type.get(mode)
    if not target_type:
        return None

    suggestions = generate_suggestions(user_id, timezone, limit=5, db=db)

    for s in suggestions:
        if s["type"] == target_type:
            return s

    return None

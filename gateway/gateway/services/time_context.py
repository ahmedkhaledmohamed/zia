"""Time-aware context service.

Provides rich temporal context for agent personalization:
- Time of day (morning, afternoon, evening, night)
- Day type (weekday, weekend, holiday)
- Season and weather hints
- Meal timing context
- School schedule awareness
"""
from datetime import datetime, date, time, timedelta
from typing import Dict, Any, List, Optional
from zoneinfo import ZoneInfo
import calendar


# US Federal Holidays (simplified - expand as needed)
US_HOLIDAYS_2024 = {
    date(2024, 1, 1): "New Year's Day",
    date(2024, 1, 15): "MLK Day",
    date(2024, 2, 19): "Presidents Day",
    date(2024, 5, 27): "Memorial Day",
    date(2024, 6, 19): "Juneteenth",
    date(2024, 7, 4): "Independence Day",
    date(2024, 9, 2): "Labor Day",
    date(2024, 10, 14): "Columbus Day",
    date(2024, 11, 11): "Veterans Day",
    date(2024, 11, 28): "Thanksgiving",
    date(2024, 12, 25): "Christmas",
}

US_HOLIDAYS_2025 = {
    date(2025, 1, 1): "New Year's Day",
    date(2025, 1, 20): "MLK Day",
    date(2025, 2, 17): "Presidents Day",
    date(2025, 5, 26): "Memorial Day",
    date(2025, 6, 19): "Juneteenth",
    date(2025, 7, 4): "Independence Day",
    date(2025, 9, 1): "Labor Day",
    date(2025, 10, 13): "Columbus Day",
    date(2025, 11, 11): "Veterans Day",
    date(2025, 11, 27): "Thanksgiving",
    date(2025, 12, 25): "Christmas",
}

US_HOLIDAYS_2026 = {
    date(2026, 1, 1): "New Year's Day",
    date(2026, 1, 19): "MLK Day",
    date(2026, 2, 16): "Presidents Day",
    date(2026, 5, 25): "Memorial Day",
    date(2026, 6, 19): "Juneteenth",
    date(2026, 7, 4): "Independence Day",
    date(2026, 9, 7): "Labor Day",
    date(2026, 10, 12): "Columbus Day",
    date(2026, 11, 11): "Veterans Day",
    date(2026, 11, 26): "Thanksgiving",
    date(2026, 12, 25): "Christmas",
}

# Summer break approximation (varies by region)
SUMMER_BREAK_START = (6, 1)   # June 1
SUMMER_BREAK_END = (8, 20)    # August 20

# School day times
TYPICAL_SCHOOL_START = time(8, 0)
TYPICAL_SCHOOL_END = time(15, 0)


def get_time_context(
    user_timezone: Optional[str] = None,
    user_schedule: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build comprehensive time context for agent use.

    Args:
        user_timezone: User's timezone (e.g., "America/New_York")
        user_schedule: User's schedule preferences from profile

    Returns:
        Dictionary with rich temporal context
    """
    # Default to US Eastern if no timezone
    try:
        tz = ZoneInfo(user_timezone) if user_timezone else ZoneInfo("America/New_York")
    except Exception:
        tz = ZoneInfo("America/New_York")

    now = datetime.now(tz)
    today = now.date()
    current_time = now.time()

    context = {
        "current": {
            "datetime": now.isoformat(),
            "date": today.isoformat(),
            "time": current_time.strftime("%H:%M"),
            "day_of_week": today.strftime("%A"),
            "day_of_week_short": today.strftime("%a"),
            "month": today.strftime("%B"),
            "year": today.year,
        },
        "time_of_day": _get_time_of_day(current_time),
        "day_type": _get_day_type(today, user_schedule),
        "meal_context": _get_meal_context(current_time),
        "season": _get_season(today),
        "school_context": _get_school_context(today, current_time, user_schedule),
        "upcoming": _get_upcoming_context(today),
        "relative_times": _get_relative_times(now, tz),
    }

    # Add user-specific schedule context
    if user_schedule:
        context["user_schedule"] = _apply_user_schedule(now, user_schedule)

    return context


def _get_time_of_day(current_time: time) -> Dict[str, Any]:
    """Determine time of day period."""
    hour = current_time.hour

    if 5 <= hour < 9:
        period = "early_morning"
        label = "Early Morning"
        description = "Great time for breakfast planning and morning routines"
    elif 9 <= hour < 12:
        period = "morning"
        label = "Morning"
        description = "Good time for meal prep and planning"
    elif 12 <= hour < 14:
        period = "midday"
        label = "Midday"
        description = "Lunch time - think about afternoon activities"
    elif 14 <= hour < 17:
        period = "afternoon"
        label = "Afternoon"
        description = "After-school time - snacks and homework"
    elif 17 <= hour < 19:
        period = "early_evening"
        label = "Early Evening"
        description = "Dinner prep and family time"
    elif 19 <= hour < 21:
        period = "evening"
        label = "Evening"
        description = "Wind-down time - bedtime routines approaching"
    elif 21 <= hour < 23:
        period = "late_evening"
        label = "Late Evening"
        description = "Bedtime routines in progress"
    else:
        period = "night"
        label = "Night"
        description = "Rest time"

    return {
        "period": period,
        "label": label,
        "description": description,
        "hour": hour,
        "is_daytime": 6 <= hour < 20,
        "is_bedtime_window": 18 <= hour < 22,
        "is_meal_prep_time": 16 <= hour < 18,
    }


def _get_day_type(today: date, user_schedule: Optional[Dict] = None) -> Dict[str, Any]:
    """Determine type of day (weekday, weekend, holiday)."""
    day_of_week = today.weekday()  # 0 = Monday, 6 = Sunday
    is_weekend = day_of_week >= 5

    # Check holidays
    holidays = {**US_HOLIDAYS_2024, **US_HOLIDAYS_2025, **US_HOLIDAYS_2026}
    holiday_name = holidays.get(today)
    is_holiday = holiday_name is not None

    # Check if school day (simplified)
    is_school_day = not is_weekend and not is_holiday and not _is_summer_break(today)

    # Check user-defined schedule
    is_custom_day_off = False
    if user_schedule:
        days_off = user_schedule.get("days_off", [])
        if today.strftime("%A").lower() in [d.lower() for d in days_off]:
            is_custom_day_off = True
            is_school_day = False

    return {
        "is_weekend": is_weekend,
        "is_weekday": not is_weekend,
        "is_holiday": is_holiday,
        "holiday_name": holiday_name,
        "is_school_day": is_school_day,
        "is_day_off": is_weekend or is_holiday or is_custom_day_off,
        "day_label": _get_day_label(is_weekend, is_holiday, holiday_name),
    }


def _get_day_label(is_weekend: bool, is_holiday: bool, holiday_name: Optional[str]) -> str:
    """Get human-readable day label."""
    if is_holiday and holiday_name:
        return f"{holiday_name} (Holiday)"
    if is_weekend:
        return "Weekend"
    return "Weekday"


def _is_summer_break(today: date) -> bool:
    """Check if date is during summer break."""
    month, day = today.month, today.day
    start_month, start_day = SUMMER_BREAK_START
    end_month, end_day = SUMMER_BREAK_END

    if month > start_month and month < end_month:
        return True
    if month == start_month and day >= start_day:
        return True
    if month == end_month and day <= end_day:
        return True
    return False


def _get_meal_context(current_time: time) -> Dict[str, Any]:
    """Get meal-related time context."""
    hour = current_time.hour

    # Determine current/next meal
    if hour < 10:
        current_meal = "breakfast"
        next_meal = "lunch"
        time_to_next = "a few hours"
    elif hour < 14:
        current_meal = "lunch"
        next_meal = "dinner"
        time_to_next = "a few hours"
    elif hour < 18:
        current_meal = "snack"
        next_meal = "dinner"
        time_to_next = f"{18 - hour} hours" if hour < 17 else "soon"
    else:
        current_meal = "dinner"
        next_meal = "breakfast (tomorrow)"
        time_to_next = "tomorrow morning"

    # Meal prep urgency
    if 15 <= hour < 17:
        prep_urgency = "good_time"
        prep_message = "Good time to start dinner prep"
    elif 17 <= hour < 18:
        prep_urgency = "should_start"
        prep_message = "Should start dinner prep soon"
    elif 18 <= hour < 19:
        prep_urgency = "urgent"
        prep_message = "Dinner time - quick meals recommended"
    else:
        prep_urgency = "not_urgent"
        prep_message = None

    return {
        "current_meal": current_meal,
        "next_meal": next_meal,
        "time_to_next_meal": time_to_next,
        "is_breakfast_time": 6 <= hour < 10,
        "is_lunch_time": 11 <= hour < 14,
        "is_dinner_time": 17 <= hour < 20,
        "is_snack_time": 14 <= hour < 17,
        "prep_urgency": prep_urgency,
        "prep_message": prep_message,
    }


def _get_season(today: date) -> Dict[str, Any]:
    """Get seasonal context."""
    month = today.month

    if month in [3, 4, 5]:
        season = "spring"
        foods_in_season = ["asparagus", "strawberries", "peas", "artichokes", "spinach"]
        activities = ["outdoor play", "gardening", "nature walks"]
    elif month in [6, 7, 8]:
        season = "summer"
        foods_in_season = ["tomatoes", "corn", "berries", "watermelon", "zucchini", "peaches"]
        activities = ["swimming", "outdoor activities", "picnics", "camps"]
    elif month in [9, 10, 11]:
        season = "fall"
        foods_in_season = ["apples", "pumpkin", "squash", "sweet potatoes", "pears"]
        activities = ["back to school", "apple picking", "indoor crafts"]
    else:
        season = "winter"
        foods_in_season = ["citrus", "root vegetables", "kale", "brussels sprouts"]
        activities = ["indoor play", "baking", "cozy routines"]

    return {
        "season": season,
        "foods_in_season": foods_in_season,
        "seasonal_activities": activities,
        "is_cold_weather": month in [11, 12, 1, 2],
        "is_warm_weather": month in [5, 6, 7, 8, 9],
    }


def _get_school_context(
    today: date,
    current_time: time,
    user_schedule: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Get school-related context."""
    is_summer = _is_summer_break(today)
    is_weekend = today.weekday() >= 5

    if is_summer:
        return {
            "is_summer_break": True,
            "is_school_hours": False,
            "school_status": "summer_break",
            "message": "Summer break - flexible schedule",
        }

    if is_weekend:
        return {
            "is_summer_break": False,
            "is_school_hours": False,
            "school_status": "weekend",
            "message": "Weekend - no school",
        }

    # Weekday during school year
    hour = current_time.hour

    if hour < 8:
        status = "before_school"
        message = "Before school - morning routine time"
    elif 8 <= hour < 15:
        status = "school_hours"
        message = "Kids at school"
    elif 15 <= hour < 18:
        status = "after_school"
        message = "After school - homework and activities"
    else:
        status = "evening"
        message = "Evening - family time"

    return {
        "is_summer_break": False,
        "is_school_hours": 8 <= hour < 15,
        "school_status": status,
        "message": message,
        "is_homework_time": 15 <= hour < 19,
    }


def _get_upcoming_context(today: date) -> Dict[str, Any]:
    """Get context about upcoming days."""
    tomorrow = today + timedelta(days=1)

    # Days until weekend
    days_until_weekend = (5 - today.weekday()) % 7
    if days_until_weekend == 0 and today.weekday() < 5:
        days_until_weekend = 5 - today.weekday()

    # Find next holiday
    holidays = {**US_HOLIDAYS_2024, **US_HOLIDAYS_2025, **US_HOLIDAYS_2026}
    next_holiday = None
    days_until_holiday = None
    for hdate, hname in sorted(holidays.items()):
        if hdate > today:
            next_holiday = hname
            days_until_holiday = (hdate - today).days
            break

    return {
        "tomorrow": {
            "date": tomorrow.isoformat(),
            "day": tomorrow.strftime("%A"),
            "is_weekend": tomorrow.weekday() >= 5,
        },
        "days_until_weekend": days_until_weekend,
        "is_friday": today.weekday() == 4,
        "is_sunday": today.weekday() == 6,
        "next_holiday": next_holiday,
        "days_until_holiday": days_until_holiday,
    }


def _get_relative_times(now: datetime, tz: ZoneInfo) -> Dict[str, str]:
    """Get relative time references."""
    today = now.date()

    # Tonight
    tonight_start = datetime.combine(today, time(18, 0), tzinfo=tz)

    # This weekend
    days_to_saturday = (5 - today.weekday()) % 7
    if days_to_saturday == 0 and today.weekday() == 5:
        this_saturday = today
    elif days_to_saturday == 0:
        days_to_saturday = 7
        this_saturday = today + timedelta(days=days_to_saturday)
    else:
        this_saturday = today + timedelta(days=days_to_saturday)

    this_sunday = this_saturday + timedelta(days=1)

    return {
        "tonight": tonight_start.isoformat(),
        "tomorrow": (today + timedelta(days=1)).isoformat(),
        "this_weekend_start": this_saturday.isoformat(),
        "this_weekend_end": this_sunday.isoformat(),
        "next_week_start": (today + timedelta(days=(7 - today.weekday()))).isoformat(),
    }


def _apply_user_schedule(now: datetime, schedule: Dict[str, Any]) -> Dict[str, Any]:
    """Apply user's custom schedule to context."""
    result = {}

    # Bedtime schedule
    bedtime = schedule.get("bedtime", {})
    if bedtime:
        is_weekend = now.weekday() >= 5
        target_bedtime_str = bedtime.get("weekend" if is_weekend else "weekday")
        wind_down = bedtime.get("wind_down_minutes", 30)

        if target_bedtime_str:
            try:
                # Parse time string (e.g., "20:00" or "8:00 PM")
                if ":" in target_bedtime_str:
                    parts = target_bedtime_str.replace(" PM", "").replace(" AM", "").split(":")
                    hour, minute = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
                    if "PM" in target_bedtime_str.upper() and hour < 12:
                        hour += 12

                    target_bedtime = time(hour, minute)
                    wind_down_start = datetime.combine(now.date(), target_bedtime) - timedelta(minutes=wind_down)

                    # Calculate time until bedtime
                    bedtime_dt = datetime.combine(now.date(), target_bedtime, tzinfo=now.tzinfo)
                    if bedtime_dt < now:
                        bedtime_dt += timedelta(days=1)

                    minutes_until = int((bedtime_dt - now).total_seconds() / 60)

                    result["bedtime"] = {
                        "target": target_bedtime_str,
                        "wind_down_start": wind_down_start.time().strftime("%H:%M"),
                        "minutes_until_bedtime": minutes_until,
                        "is_wind_down_time": minutes_until <= wind_down,
                        "is_past_bedtime": minutes_until < 0,
                    }
            except (ValueError, TypeError):
                pass

    return result


def interpret_temporal_reference(
    phrase: str,
    time_context: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Interpret temporal references in user input.

    "Plan dinner for tonight" → specific date/time
    "This weekend's meals" → Saturday-Sunday
    "Tomorrow's routine" → next day
    """
    phrase_lower = phrase.lower()
    result = {"interpreted": False, "original": phrase}

    # Tonight
    if "tonight" in phrase_lower:
        result.update({
            "interpreted": True,
            "reference": "tonight",
            "date": time_context["current"]["date"],
            "time_range": "evening",
            "specific_time": time_context["relative_times"]["tonight"],
        })

    # Tomorrow
    elif "tomorrow" in phrase_lower:
        result.update({
            "interpreted": True,
            "reference": "tomorrow",
            "date": time_context["relative_times"]["tomorrow"],
        })

    # This weekend
    elif "this weekend" in phrase_lower or ("weekend" in phrase_lower and "next" not in phrase_lower):
        result.update({
            "interpreted": True,
            "reference": "this_weekend",
            "start_date": time_context["relative_times"]["this_weekend_start"],
            "end_date": time_context["relative_times"]["this_weekend_end"],
        })

    # This week
    elif "this week" in phrase_lower:
        result.update({
            "interpreted": True,
            "reference": "this_week",
            "start_date": time_context["current"]["date"],
            "end_date": time_context["relative_times"]["next_week_start"],
        })

    # Next week
    elif "next week" in phrase_lower:
        result.update({
            "interpreted": True,
            "reference": "next_week",
            "start_date": time_context["relative_times"]["next_week_start"],
        })

    return result


def build_time_hints_for_meals(time_context: Dict[str, Any], temporal_ref: Dict[str, Any]) -> List[str]:
    """
    Build time-aware hints for meal planning.

    Returns a list of hint strings to include in the prompt.
    """
    hints = []

    time_of_day = time_context.get("time_of_day", {})
    meal_context = time_context.get("meal_context", {})
    day_type = time_context.get("day_type", {})
    season = time_context.get("season", {})
    school_ctx = time_context.get("school_context", {})

    # Current meal relevance
    if meal_context.get("is_dinner_time"):
        hints.append("⏰ It's dinner time - suggest quick meals that can be ready in 30 minutes or less")
    elif meal_context.get("prep_urgency") == "should_start":
        hints.append("⏰ Dinner prep time - meals should be planned for cooking soon")
    elif meal_context.get("prep_urgency") == "good_time":
        hints.append("⏰ Good time for meal prep - can suggest recipes that take 45-60 minutes")

    # Day type awareness
    if day_type.get("is_weekend"):
        hints.append("🗓 Weekend - can suggest more elaborate recipes or family cooking projects")
    elif day_type.get("is_holiday"):
        holiday = day_type.get("holiday_name", "holiday")
        hints.append(f"🎉 It's {holiday} - consider festive or special meals")
    elif school_ctx.get("school_status") == "after_school":
        hints.append("🏫 After school - kids may need snacks, dinner should be kid-friendly")

    # Seasonal awareness
    if season.get("foods_in_season"):
        seasonal_foods = ", ".join(season["foods_in_season"][:5])
        hints.append(f"🌱 In season now: {seasonal_foods}")

    # Temporal reference
    if temporal_ref.get("interpreted"):
        ref = temporal_ref.get("reference")
        if ref == "tonight":
            hints.append("📅 Planning for TONIGHT - prioritize quick, easy meals")
        elif ref == "this_weekend":
            hints.append("📅 Planning for the WEEKEND - can be more adventurous")
        elif ref == "this_week":
            hints.append("📅 Planning for the WEEK - include variety and prep-ahead options")

    return hints


def build_time_hints_for_routines(time_context: Dict[str, Any]) -> List[str]:
    """
    Build time-aware hints for routine planning.

    Returns a list of hint strings to include in the prompt.
    """
    hints = []

    time_of_day = time_context.get("time_of_day", {})
    day_type = time_context.get("day_type", {})
    user_schedule = time_context.get("user_schedule", {})
    bedtime_ctx = user_schedule.get("bedtime", {})

    # Bedtime urgency
    if bedtime_ctx:
        mins_until = bedtime_ctx.get("minutes_until_bedtime", 999)
        if bedtime_ctx.get("is_past_bedtime"):
            hints.append("⚠️ It's past target bedtime - suggest abbreviated wind-down routine")
        elif bedtime_ctx.get("is_wind_down_time"):
            hints.append(f"🌙 Wind-down time! {mins_until} minutes until bedtime")
        elif mins_until < 120:
            hints.append(f"🕐 {mins_until} minutes until bedtime - start planning wind-down")

    # Time of day awareness
    if time_of_day.get("period") == "late_evening":
        hints.append("🌙 Late evening - focus on calming activities")
    elif time_of_day.get("period") == "evening":
        hints.append("🌆 Evening - good time to start bedtime routine")
    elif time_of_day.get("period") == "early_morning":
        hints.append("☀️ Early morning - this might be for a morning routine instead")

    # School day awareness
    if day_type.get("is_weekend"):
        hints.append("📅 Weekend - can have a more relaxed bedtime")
    elif day_type.get("is_school_day"):
        hints.append("📚 School night - prioritize good sleep for tomorrow")

    return hints


def build_time_hints_for_chores(time_context: Dict[str, Any]) -> List[str]:
    """
    Build time-aware hints for chore planning.

    Returns a list of hint strings to include in the prompt.
    """
    hints = []

    time_of_day = time_context.get("time_of_day", {})
    day_type = time_context.get("day_type", {})
    school_ctx = time_context.get("school_context", {})

    # Day type
    if day_type.get("is_weekend"):
        hints.append("📅 Weekend - good time for bigger chores and family projects")
    elif school_ctx.get("is_homework_time"):
        hints.append("📚 Homework time - suggest quick chores that don't interfere with studying")
    elif school_ctx.get("school_status") == "school_hours":
        hints.append("🏫 Kids at school - good time for parent chores")

    # Time of day
    if time_of_day.get("is_meal_prep_time"):
        hints.append("🍽 Dinner prep time - kitchen-related chores may wait")
    elif time_of_day.get("period") == "morning":
        hints.append("☀️ Morning - quick tidy-up chores work best")
    elif time_of_day.get("is_bedtime_window"):
        hints.append("🌙 Evening - only essential chores, focus on wind-down")

    return hints

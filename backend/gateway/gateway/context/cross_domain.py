"""
Cross-Domain Context Builder — M4.3.

Aggregates data from all domains (meals, routines, chores, calendar,
knowledge graph) into a unified context dict for agent prompts.

This allows agents to be aware of each other's data:
- Meal agent knows about bedtime → suggests dinner deadline
- Routine agent knows about dinner timing → starts routine after dinner
- Chores agent knows about busy days → lighter load on activity days
"""
import re
import traceback
from datetime import datetime, timedelta, time as dtime
from typing import Dict, Any, List, Optional

from gateway.store.artifacts import list_artifacts
from gateway.store.profile import query_memories


def build_cross_domain_context(
    user_id: int,
    profile: Dict[str, Any],
    time_ctx: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build cross-domain context from all available data sources.

    Args:
        user_id: User ID
        profile: Normalized user profile (from context builder)
        time_ctx: Time context (from context builder)

    Returns:
        Dict with keys:
        - routine_context: bedtime/morning times from artifacts
        - meal_timing: dinner deadline based on bedtime
        - chore_summary: completion this week, streak info
        - schedule_constraints: day-specific notes from knowledge graph
        - cross_domain_prompt: formatted string for agent injection
    """
    result: Dict[str, Any] = {
        "routine_context": {},
        "meal_timing": {},
        "chore_summary": {},
        "schedule_constraints": [],
        "cross_domain_prompt": "",
    }

    lines = []

    # 1. Routine context → dinner deadline
    try:
        routine_info = _extract_routine_context(user_id, profile)
        result["routine_context"] = routine_info
        if routine_info.get("bedtime"):
            lines.append(f"- Bedtime: {routine_info['bedtime']}")
        if routine_info.get("dinner_deadline"):
            result["meal_timing"]["dinner_deadline"] = routine_info["dinner_deadline"]
            lines.append(f"- Dinner should be ready by {routine_info['dinner_deadline']} (before bedtime)")
        if routine_info.get("morning_routine_start"):
            lines.append(f"- Morning routine starts: {routine_info['morning_routine_start']}")
    except Exception:
        traceback.print_exc()

    # 2. Chore summary this week
    try:
        chore_info = _extract_chore_summary(user_id)
        result["chore_summary"] = chore_info
        if chore_info.get("has_schedule"):
            lines.append(f"- Chore schedule active: {chore_info.get('days_count', 0)} days planned")
        if chore_info.get("reward_eligible"):
            lines.append("- Great chore week! Consider a fun family reward activity.")
    except Exception:
        traceback.print_exc()

    # 3. Schedule constraints from knowledge graph
    try:
        constraints = _extract_schedule_constraints(user_id, time_ctx)
        result["schedule_constraints"] = constraints
        for c in constraints:
            lines.append(f"- {c}")
    except Exception:
        traceback.print_exc()

    # 4. Calendar events (from calendar sync)
    try:
        calendar_notes = _extract_calendar_notes(user_id, time_ctx)
        for note in calendar_notes:
            lines.append(f"- {note}")
    except Exception:
        traceback.print_exc()

    # Build formatted prompt section
    if lines:
        result["cross_domain_prompt"] = "\n".join(lines)

    return result


def _extract_routine_context(
    user_id: int,
    profile: Dict[str, Any],
) -> Dict[str, Any]:
    """Extract bedtime and morning routine times."""
    info: Dict[str, Any] = {}

    # First try profile schedule (most reliable)
    schedule = profile.get("schedule", {})
    bedtime_prefs = schedule.get("bedtime", {})

    weekday_bedtime = bedtime_prefs.get("weekday", "")
    weekend_bedtime = bedtime_prefs.get("weekend", "")
    wind_down = bedtime_prefs.get("wind_down_minutes", 30)

    # Use weekday bedtime as default
    bedtime_str = weekday_bedtime or weekend_bedtime
    if bedtime_str:
        info["bedtime"] = bedtime_str
        # Compute dinner deadline: bedtime - 1.5 hours
        deadline = _subtract_time(bedtime_str, 90)
        if deadline:
            info["dinner_deadline"] = deadline

    # Check latest routine artifact for additional context
    routines = list_artifacts(user_id=user_id, artifact_type="bedtime_routine", limit=1)
    if routines:
        latest = routines[0]
        payload = latest.get("payload", {})
        steps = payload.get("steps", [])
        if steps and not bedtime_str:
            # Try to infer bedtime from last step
            last_step = steps[-1]
            step_time = last_step.get("time", "")
            if step_time:
                info["bedtime"] = step_time
                deadline = _subtract_time(step_time, 90)
                if deadline:
                    info["dinner_deadline"] = deadline

    return info


def _extract_chore_summary(user_id: int) -> Dict[str, Any]:
    """Summarize chore activity this week."""
    info: Dict[str, Any] = {"has_schedule": False, "days_count": 0, "reward_eligible": False}

    chores = list_artifacts(user_id=user_id, artifact_type="chore_schedule", limit=1)
    if not chores:
        return info

    latest = chores[0]
    payload = latest.get("payload", {})
    days = payload.get("days", [])

    if days:
        info["has_schedule"] = True
        info["days_count"] = len(days)

        # Count total tasks
        total_tasks = sum(len(d.get("tasks", [])) for d in days)
        if total_tasks >= 10:
            info["reward_eligible"] = True

    return info


def _extract_schedule_constraints(
    user_id: int,
    time_ctx: Optional[Dict[str, Any]],
) -> List[str]:
    """Extract day-specific schedule constraints from knowledge graph."""
    constraints = []

    try:
        kg_memories = query_memories(
            user_id,
            kinds=["kg_schedule"],
            key_prefix="kg/",
            include_expired=False,
            limit=10,
        )
    except Exception:
        return constraints

    day_of_week = ""
    if time_ctx:
        day_of_week = time_ctx.get("day_type", {}).get("day_of_week", "").lower()

    # Activity keywords that imply time constraints
    activity_keywords = {
        "soccer", "practice", "game", "class", "lesson",
        "swim", "dance", "gymnastics", "karate", "baseball",
        "basketball", "football", "hockey", "tennis", "tutoring",
    }

    for mem in kg_memories:
        val = mem.get("value", {})
        if not isinstance(val, dict):
            continue

        subject = val.get("subject", "").lower()
        predicate = val.get("predicate", "").lower()
        obj = val.get("object", "").lower()
        fact_text = f"{subject} {predicate} {obj}"

        # Check if this schedule fact mentions today
        if day_of_week and day_of_week in fact_text:
            # Check for activity keywords
            for kw in activity_keywords:
                if kw in fact_text:
                    constraints.append(
                        f"{day_of_week.capitalize()}: {kw.capitalize()} day — "
                        f"plan for quick meals and lighter chores"
                    )
                    break

    return constraints


def _extract_calendar_notes(
    user_id: int,
    time_ctx: Optional[Dict[str, Any]],
) -> List[str]:
    """Extract calendar event notes from synced calendar data."""
    notes = []

    # Calendar events stored as kg_schedule with calendar/ prefix
    try:
        cal_memories = query_memories(
            user_id,
            kinds=["kg_schedule"],
            key_prefix="calendar/",
            include_expired=False,
            limit=10,
        )
    except Exception:
        return notes

    now = datetime.now()
    week_ahead = now + timedelta(days=7)

    for mem in cal_memories:
        val = mem.get("value", {})
        if not isinstance(val, dict):
            continue

        title = val.get("title", val.get("subject", ""))
        event_date_str = val.get("date", val.get("start", ""))
        implication = val.get("implication", "")

        # Parse date
        event_date = None
        if event_date_str:
            try:
                event_date = datetime.fromisoformat(
                    event_date_str.replace("Z", "+00:00")
                ).replace(tzinfo=None)
            except (ValueError, TypeError):
                pass

        # Only include upcoming events (within 7 days)
        if event_date and now <= event_date <= week_ahead:
            day_name = event_date.strftime("%A")
            if "guest" in title.lower() or "dinner party" in title.lower():
                notes.append(f"{day_name}: Guests expected — plan larger portions")
            elif implication:
                notes.append(f"{day_name}: {title} — {implication}")
            else:
                notes.append(f"{day_name}: {title}")

    return notes


def _subtract_time(time_str: str, minutes: int) -> Optional[str]:
    """Subtract minutes from a time string like '7:30 PM' or '19:30'."""
    try:
        # Try common formats
        for fmt in ("%I:%M %p", "%I:%M%p", "%H:%M", "%I %p"):
            try:
                t = datetime.strptime(time_str.strip(), fmt)
                result = t - timedelta(minutes=minutes)
                return result.strftime("%-I:%M %p")
            except ValueError:
                continue

        # Try extracting hours and minutes with regex
        match = re.match(r"(\d{1,2}):?(\d{2})?\s*(am|pm)?", time_str.strip(), re.IGNORECASE)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2) or 0)
            ampm = (match.group(3) or "").lower()
            if ampm == "pm" and hour != 12:
                hour += 12
            elif ampm == "am" and hour == 12:
                hour = 0
            t = datetime(2000, 1, 1, hour, minute)
            result = t - timedelta(minutes=minutes)
            return result.strftime("%-I:%M %p")
    except Exception:
        pass

    return None

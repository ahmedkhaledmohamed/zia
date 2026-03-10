"""
Relevance Scorer for Proactive AI v2.

M4.2: Scores suggestion candidates by relevance using multiple signals:
- knowledge_match: Alignment with family knowledge graph facts
- time_match: Temporal relevance (right time, day, season)
- usage_match: Addresses observed usage patterns (variety, frequency)
- calendar_match: Alignment with upcoming events/milestones
"""
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple


# Keywords that map knowledge graph facts to suggestion domains
SCHEDULE_KEYWORDS = {
    "soccer": "quick_dinner",
    "practice": "quick_dinner",
    "game": "quick_dinner",
    "class": "quick_dinner",
    "lesson": "quick_dinner",
    "swim": "quick_dinner",
    "dance": "quick_dinner",
    "gymnastics": "quick_dinner",
    "karate": "quick_dinner",
    "baseball": "quick_dinner",
    "basketball": "quick_dinner",
    "football": "quick_dinner",
    "hockey": "quick_dinner",
    "tennis": "quick_dinner",
}

# Day name aliases for schedule matching
DAY_ALIASES = {
    "monday": 0, "mon": 0,
    "tuesday": 1, "tue": 1, "tues": 1,
    "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "thurs": 3,
    "friday": 4, "fri": 4,
    "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
}


class RelevanceScorer:
    """Scores suggestion candidates using knowledge graph, time, usage, and calendar signals."""

    def __init__(
        self,
        knowledge_facts: List[Dict[str, Any]],
        time_ctx: Dict[str, Any],
        meal_patterns: Dict[str, int],
        calendar_events: Optional[List[Dict[str, Any]]] = None,
    ):
        self.knowledge_facts = knowledge_facts or []
        self.time_ctx = time_ctx or {}
        self.meal_patterns = meal_patterns or {}
        self.calendar_events = calendar_events or []

        # Pre-parse knowledge facts into categories
        self._schedule_facts = []
        self._preference_facts = []
        self._pattern_facts = []
        for fact in self.knowledge_facts:
            val = fact.get("value", {})
            if not isinstance(val, dict):
                continue
            category = val.get("category", "")
            if category == "schedule":
                self._schedule_facts.append(val)
            elif category == "preference":
                self._preference_facts.append(val)
            elif category == "pattern":
                self._pattern_facts.append(val)

    def score(self, suggestion: Dict[str, Any]) -> float:
        """
        Compute relevance score (0.0 - 1.0) for a suggestion.

        Weights:
        - knowledge_match: 0.35
        - time_match: 0.25
        - usage_match: 0.25
        - calendar_match: 0.15
        """
        km = self._knowledge_match(suggestion)
        tm = self._time_match(suggestion)
        um = self._usage_match(suggestion)
        cm = self._calendar_match(suggestion)

        score = (km * 0.35) + (tm * 0.25) + (um * 0.25) + (cm * 0.15)
        return round(min(1.0, score), 3)

    def get_context_reason(self, suggestion: Dict[str, Any]) -> str:
        """
        Generate a human-readable reason for why this suggestion was chosen.
        Returns empty string if no strong signal found.
        """
        reasons = []

        # Check schedule-based reasons
        day_of_week = self.time_ctx.get("day_type", {}).get("day_of_week", "")
        for fact in self._schedule_facts:
            subject = fact.get("subject", "").lower()
            obj = fact.get("object", "").lower()
            if day_of_week.lower() in subject or day_of_week.lower() in obj:
                reasons.append(f"Based on: {fact.get('subject', '')} {fact.get('predicate', '')} {fact.get('object', '')}")
                break

        # Check preference-based reasons
        if suggestion.get("type") in ("meal_plan", "knowledge_personalized"):
            for fact in self._preference_facts:
                subject = fact.get("subject", "")
                obj = fact.get("object", "")
                if subject and obj:
                    reasons.append(f"Because {subject} loves {obj}")
                    break

        # Check usage pattern reasons
        if suggestion.get("_pattern_trigger"):
            reasons.append(suggestion["_pattern_trigger"])

        # Check calendar reasons
        if suggestion.get("_calendar_trigger"):
            reasons.append(suggestion["_calendar_trigger"])

        return reasons[0] if reasons else ""

    def _knowledge_match(self, suggestion: Dict[str, Any]) -> float:
        """Score based on alignment with knowledge graph facts."""
        if not self.knowledge_facts:
            return 0.0

        stype = suggestion.get("type", "")
        score = 0.0

        # Schedule facts: if today matches a schedule fact → boost activity-related suggestions
        day_of_week = self.time_ctx.get("day_type", {}).get("day_of_week", "").lower()
        for fact in self._schedule_facts:
            fact_text = f"{fact.get('subject', '')} {fact.get('predicate', '')} {fact.get('object', '')}".lower()
            # Check if this schedule fact mentions today
            if day_of_week in fact_text:
                # Check if any activity keyword matches
                for kw, domain in SCHEDULE_KEYWORDS.items():
                    if kw in fact_text:
                        if stype == "meal_plan" and domain == "quick_dinner":
                            score = max(score, 0.9)
                        break

        # Preference facts: boost personalized suggestions
        for fact in self._preference_facts:
            obj = fact.get("object", "").lower()
            desc = suggestion.get("description", "").lower()
            if obj and obj in desc:
                score = max(score, 0.8)

        # Pattern facts: boost when addressing observed patterns
        for fact in self._pattern_facts:
            obj = fact.get("object", "").lower()
            if "bedtime" in obj and stype == "bedtime_routine":
                score = max(score, 0.7)
            if "meal" in obj or "dinner" in obj:
                if stype == "meal_plan":
                    score = max(score, 0.6)

        return score

    def _time_match(self, suggestion: Dict[str, Any]) -> float:
        """Score based on temporal relevance."""
        time_of_day = self.time_ctx.get("time_of_day", {})
        hour = time_of_day.get("hour", 12)
        is_weekend = self.time_ctx.get("day_type", {}).get("is_weekend", False)
        stype = suggestion.get("type", "")

        # Perfect timing windows
        if stype == "meal_plan" and 15 <= hour <= 17:
            return 0.9  # Dinner planning time
        if stype == "bedtime_routine" and 18 <= hour <= 20:
            return 0.9  # Bedtime prep
        if stype == "morning_routine" and 6 <= hour <= 8:
            return 0.9
        if stype == "chores" and is_weekend and 10 <= hour <= 14:
            return 0.8
        if stype == "grocery_list" and is_weekend and 9 <= hour <= 12:
            return 0.8
        if stype == "weekly_reset" and is_weekend:
            return 0.7

        # Reasonable but not perfect timing
        if stype == "meal_plan" and 11 <= hour <= 18:
            return 0.5
        if stype == "bedtime_routine" and 17 <= hour <= 21:
            return 0.5

        return 0.2  # Default low score

    def _usage_match(self, suggestion: Dict[str, Any]) -> float:
        """Score based on addressing usage patterns (e.g., meal variety)."""
        stype = suggestion.get("type", "")

        if stype == "meal_plan" and self.meal_patterns:
            # Check for overused meal types
            max_count = max(self.meal_patterns.values()) if self.meal_patterns else 0
            if max_count >= 3:
                return 0.9  # Strong signal: variety needed
            if max_count >= 2:
                return 0.5

        return 0.3  # Default moderate score

    def _calendar_match(self, suggestion: Dict[str, Any]) -> float:
        """Score based on calendar events (birthdays, milestones)."""
        if not self.calendar_events:
            return 0.0

        now = datetime.now()
        stype = suggestion.get("type", "")

        for event in self.calendar_events:
            event_date_str = event.get("date", "")
            event_type = event.get("type", "")
            try:
                event_date = datetime.fromisoformat(event_date_str.replace("Z", "+00:00")).replace(tzinfo=None)
                days_until = (event_date - now).days

                # Birthday within 30 days → routine update suggestion
                if event_type == "birthday" and 0 <= days_until <= 30:
                    if stype == "bedtime_routine":
                        return 0.8
                    if stype == "meal_plan":
                        return 0.6

                # Upcoming event within 3 days → relevant suggestions
                if 0 <= days_until <= 3:
                    return 0.5
            except (ValueError, TypeError):
                continue

        return 0.0


def analyze_meal_patterns(artifacts: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Analyze meal plan artifacts from the last 7 days for pattern detection.

    Counts occurrences of common meal categories/ingredients.
    Returns dict of {category: count}.
    """
    cutoff = datetime.now() - timedelta(days=7)
    patterns: Dict[str, int] = {}

    # Common meal keywords to track
    MEAL_KEYWORDS = {
        "pasta": ["pasta", "spaghetti", "penne", "fusilli", "macaroni", "lasagna", "noodle"],
        "chicken": ["chicken", "poultry", "hen"],
        "rice": ["rice", "risotto", "fried rice"],
        "pizza": ["pizza", "flatbread"],
        "soup": ["soup", "stew", "chili", "chowder"],
        "sandwich": ["sandwich", "wrap", "burrito", "taco"],
        "fish": ["fish", "salmon", "tuna", "shrimp", "seafood"],
        "beef": ["beef", "steak", "burger", "ground beef", "meatball"],
    }

    for artifact in artifacts:
        created_at = artifact.get("created_at")
        if not created_at:
            continue

        # Check if within 7 days
        if isinstance(created_at, str):
            try:
                created_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                continue
        elif isinstance(created_at, datetime):
            created_dt = created_at.replace(tzinfo=None)
        else:
            continue

        if created_dt < cutoff:
            continue

        # Extract text to analyze
        payload = artifact.get("payload", {})
        plan_text = payload.get("plan_text", "").lower()
        title = artifact.get("title", "").lower()
        combined = f"{title} {plan_text}"

        # Count keyword occurrences
        for category, keywords in MEAL_KEYWORDS.items():
            for kw in keywords:
                if kw in combined:
                    patterns[category] = patterns.get(category, 0) + 1
                    break  # Count once per artifact per category

    return patterns


def parse_calendar_context(calendar_json: Optional[str]) -> List[Dict[str, Any]]:
    """
    Parse calendar context from query parameter.

    Expects JSON array of events:
    [{"title": "Emma's Birthday", "date": "2026-04-15", "type": "birthday"}]
    """
    if not calendar_json:
        return []

    import json
    try:
        events = json.loads(calendar_json)
        if isinstance(events, list):
            return events
    except (json.JSONDecodeError, TypeError):
        pass

    return []

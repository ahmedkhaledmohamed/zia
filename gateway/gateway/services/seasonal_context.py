"""
Seasonal & Cultural Awareness Service (M8.2)

Provides temporal and cultural context for agent personalization:
- Seasonal produce by month (Northern Hemisphere)
- Upcoming holidays with meal context
- Cultural celebrations from user profile
- Cooking style suggestions by season
- School schedule status
"""

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Seasonal produce by month (Northern Hemisphere)
# ---------------------------------------------------------------------------

SEASONAL_PRODUCE: Dict[str, Dict[int, List[str]]] = {
    "northern": {
        1: ["citrus", "root vegetables", "kale", "winter squash"],
        2: ["citrus", "cabbage", "turnips", "leeks"],
        3: ["artichokes", "asparagus", "peas", "spinach"],
        4: ["asparagus", "strawberries", "radishes", "spring onions"],
        5: ["strawberries", "cherries", "snap peas", "lettuce"],
        6: ["berries", "stone fruit", "corn", "tomatoes", "cucumbers"],
        7: ["watermelon", "tomatoes", "zucchini", "peaches", "blueberries"],
        8: ["melons", "peppers", "eggplant", "corn", "figs"],
        9: ["apples", "grapes", "pears", "sweet potatoes"],
        10: ["pumpkin", "squash", "apples", "cranberries"],
        11: ["sweet potatoes", "Brussels sprouts", "pears", "pomegranates"],
        12: ["citrus", "root vegetables", "kale", "Brussels sprouts"],
    },
}

# ---------------------------------------------------------------------------
# US holidays with meal context  (month, day_start, day_end)
# ---------------------------------------------------------------------------

HOLIDAYS: Dict[Tuple[int, int, int], Tuple[str, str]] = {
    (1, 1, 1): ("New Year's Day", "Fresh start meals"),
    (2, 14, 14): ("Valentine's Day", "Heart-shaped foods, family dinner"),
    (3, 17, 17): ("St. Patrick's Day", "Green-themed foods"),
    (4, 20, 20): ("Easter", "Brunch, ham, spring dishes"),
    (5, 5, 5): ("Cinco de Mayo", "Mexican-inspired dishes"),
    (5, 11, 11): ("Mother's Day", "Special brunch or dinner"),
    (6, 15, 15): ("Father's Day", "BBQ, grilling favorites"),
    (7, 4, 4): ("Independence Day", "BBQ, grilling, picnic foods"),
    (9, 1, 1): ("Labor Day", "End-of-summer cookout"),
    (10, 31, 31): ("Halloween", "Fun themed snacks, pumpkin"),
    (11, 20, 28): ("Thanksgiving", "Big family dinner, turkey, sides"),
    (12, 24, 25): ("Christmas", "Holiday feast, cookies"),
    (12, 31, 31): ("New Year's Eve", "Festive appetizers, family celebration"),
}

# ---------------------------------------------------------------------------
# Cultural celebrations (keyed by cultural_background value)
# ---------------------------------------------------------------------------

CULTURAL_CELEBRATIONS: Dict[str, List[Dict[str, Any]]] = {
    "muslim": [
        {"name": "Ramadan", "month_range": (3, 4), "context": "Iftar meals, suhoor, dates and water"},
        {"name": "Eid al-Fitr", "month_range": (4, 4), "context": "Festive sweets, family feast"},
        {"name": "Eid al-Adha", "month_range": (6, 7), "context": "Family feast, sharing meals"},
    ],
    "jewish": [
        {"name": "Hanukkah", "month_range": (11, 12), "context": "Latkes, sufganiyot, dairy dishes"},
        {"name": "Passover", "month_range": (3, 4), "context": "Seder plate, matzo-based meals"},
        {"name": "Rosh Hashanah", "month_range": (9, 10), "context": "Apples and honey, round challah"},
    ],
    "hindu": [
        {"name": "Diwali", "month_range": (10, 11), "context": "Sweets, festive meals, mithai"},
        {"name": "Holi", "month_range": (3, 3), "context": "Colorful foods, gujiya, thandai"},
    ],
    "chinese": [
        {"name": "Lunar New Year", "month_range": (1, 2), "context": "Dumplings, reunion dinner, noodles"},
        {"name": "Mid-Autumn Festival", "month_range": (9, 10), "context": "Mooncakes, family gathering"},
    ],
    "korean": [
        {"name": "Chuseok", "month_range": (9, 10), "context": "Songpyeon, jeon, family feast"},
        {"name": "Seollal", "month_range": (1, 2), "context": "Tteokguk, traditional dishes"},
    ],
    "mexican": [
        {"name": "Dia de los Muertos", "month_range": (10, 11), "context": "Pan de muerto, sugar skulls, tamales"},
    ],
}

# ---------------------------------------------------------------------------
# Cooking styles by season
# ---------------------------------------------------------------------------

COOKING_STYLES_BY_SEASON: Dict[str, List[str]] = {
    "winter": ["slow cooker", "soups", "stews", "casseroles", "baking", "braising"],
    "spring": ["salads", "light pastas", "grilled vegetables", "stir-fry"],
    "summer": ["grilling", "no-cook meals", "salads", "smoothies", "cold soups"],
    "fall": ["roasting", "one-pot meals", "warm spices", "baking", "chili"],
}


class SeasonalContext:
    """Builds seasonal, holiday, and cultural context for agent prompts."""

    def get_context(self, *, now: Optional[datetime] = None, profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Return season, produce, holidays, cooking styles, school status.

        Args:
            now: Override current datetime (useful for testing).
            profile: User profile dict for cultural background lookup.

        Returns:
            Dictionary with seasonal context fields.
        """
        now = now or datetime.now()
        today = now.date() if isinstance(now, datetime) else now
        month = today.month

        season = self._get_season(month)
        produce = SEASONAL_PRODUCE["northern"].get(month, [])
        holidays = self._upcoming_holidays(today, days_ahead=14)
        cooking = COOKING_STYLES_BY_SEASON.get(season, [])
        school = self._school_status(today)

        # Cultural celebrations from profile
        backgrounds = self._extract_cultural_backgrounds(profile)
        cultural = self._cultural_celebrations(today, backgrounds)

        return {
            "season": season,
            "seasonal_produce": produce,
            "upcoming_holidays": holidays,
            "cooking_styles": cooking,
            "school_status": school,
            "cultural_celebrations": cultural,
        }

    def get_prompt_injection(self, *, now: Optional[datetime] = None, profile: Optional[Dict[str, Any]] = None) -> str:
        """Return formatted string to inject into agent prompts.

        Args:
            now: Override current datetime (useful for testing).
            profile: User profile dict.

        Returns:
            Multi-line string with seasonal context, or empty string.
        """
        ctx = self.get_context(now=now, profile=profile)
        lines: List[str] = []

        lines.append(f"[Seasonal Context] Season: {ctx['season'].capitalize()}")

        if ctx["seasonal_produce"]:
            produce_str = ", ".join(ctx["seasonal_produce"])
            lines.append(f"In-season produce: {produce_str}")

        if ctx["cooking_styles"]:
            styles_str = ", ".join(ctx["cooking_styles"])
            lines.append(f"Suggested cooking styles: {styles_str}")

        if ctx["upcoming_holidays"]:
            for h in ctx["upcoming_holidays"]:
                lines.append(f"Upcoming holiday: {h['name']} — {h['meal_context']}")

        if ctx["cultural_celebrations"]:
            for c in ctx["cultural_celebrations"]:
                lines.append(f"Cultural celebration: {c['name']} — {c['context']}")

        if ctx["school_status"]:
            lines.append(f"School status: {ctx['school_status']}")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_season(month: int) -> str:
        """Map month number to season name."""
        if month in (12, 1, 2):
            return "winter"
        if month in (3, 4, 5):
            return "spring"
        if month in (6, 7, 8):
            return "summer"
        return "fall"

    @staticmethod
    def _upcoming_holidays(today: date, days_ahead: int = 14) -> List[Dict[str, str]]:
        """Return holidays within the next *days_ahead* days."""
        results: List[Dict[str, str]] = []
        end = today + timedelta(days=days_ahead)

        for (month, day_start, day_end), (name, meal_context) in HOLIDAYS.items():
            # Build date range for this year
            year = today.year
            try:
                h_start = date(year, month, day_start)
                h_end = date(year, month, day_end)
            except ValueError:
                continue

            # Check overlap with [today, today + days_ahead]
            if h_end >= today and h_start <= end:
                results.append({"name": name, "meal_context": meal_context})

        return results

    @staticmethod
    def _school_status(today: date) -> str:
        """Return a human-readable school status string."""
        month, day = today.month, today.day

        # Summer break: roughly June 1 - August 20
        if (month == 6 and day >= 1) or month == 7 or (month == 8 and day <= 20):
            return "Summer break — flexible schedules, camp activities"

        # Back to school: late August / early September
        if (month == 8 and day > 20) or (month == 9 and day <= 15):
            return "Back to school — adjusting routines, earlier bedtimes"

        # Winter break: roughly Dec 20 - Jan 5
        if (month == 12 and day >= 20) or (month == 1 and day <= 5):
            return "Winter break — holiday schedules, family time"

        # Spring break: roughly mid-March (varies widely)
        if month == 3 and 10 <= day <= 24:
            return "Spring break — relaxed schedules"

        # Regular school year
        return "School year — weekday routines in effect"

    @staticmethod
    def _cultural_celebrations(today: date, backgrounds: List[str]) -> List[Dict[str, str]]:
        """Return cultural celebrations relevant to the user's backgrounds."""
        if not backgrounds:
            return []

        month = today.month
        results: List[Dict[str, str]] = []

        for bg in backgrounds:
            celebrations = CULTURAL_CELEBRATIONS.get(bg.lower(), [])
            for cel in celebrations:
                m_start, m_end = cel["month_range"]
                if m_start <= month <= m_end:
                    results.append({"name": cel["name"], "context": cel["context"]})

        return results

    @staticmethod
    def _extract_cultural_backgrounds(profile: Optional[Dict[str, Any]]) -> List[str]:
        """Extract cultural_background list from profile."""
        if not profile:
            return []

        # Check top-level
        bg = profile.get("cultural_background")
        if bg:
            return bg if isinstance(bg, list) else [bg]

        # Check nested in preferences
        prefs = profile.get("preferences", {})
        if isinstance(prefs, dict):
            bg = prefs.get("cultural_background")
            if bg:
                return bg if isinstance(bg, list) else [bg]

        # Check nested in household
        household = profile.get("household", {})
        if isinstance(household, dict):
            bg = household.get("cultural_background")
            if bg:
                return bg if isinstance(bg, list) else [bg]

        return []

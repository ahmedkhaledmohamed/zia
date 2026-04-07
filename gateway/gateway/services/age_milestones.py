"""
Age Milestone Detection Service (M8.1)

Proactively detects when kids approach developmental milestone ages
and injects age-appropriate context into agent prompts.

Milestone ages are based on common child development stages where
capabilities, routines, and chore expectations typically shift.
"""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional


# Developmental milestones keyed by age (years).
# Each milestone describes what a child at that age can typically handle
# across the three core agent domains.
MILESTONES: Dict[int, Dict[str, str]] = {
    2: {
        "routines": "Can follow simple 2-3 step routines",
        "chores": "Put toys in bin, throw away trash",
        "meals": "Transitioning to small child servings",
        "label": "Toddler independence",
    },
    3: {
        "routines": "Can follow 3-4 step routines, learning to dress",
        "chores": "Set napkins, water plants, pick up toys",
        "meals": "Ready for kid-friendly cooking involvement",
        "label": "Preschool readiness",
    },
    5: {
        "routines": "Can manage checklist with pictures, include reading time",
        "chores": "Make bed, sort laundry, feed pets",
        "meals": "Can help measure ingredients, wash veggies",
        "label": "School-age transition",
    },
    7: {
        "routines": "Written checklists, homework block, independent bathroom",
        "chores": "Load dishwasher, vacuum, fold laundry",
        "meals": "Simple cooking (sandwiches, salads)",
        "label": "Growing independence",
    },
    10: {
        "routines": "Independent morning/bedtime with minimal prompting",
        "chores": "Cook simple meals, do laundry, clean bathroom",
        "meals": "Follow recipes independently",
        "label": "Pre-teen capability",
    },
    13: {
        "routines": "Self-managed, homework planning, social scheduling",
        "chores": "Manage household tasks independently",
        "meals": "Plan and cook family meals",
        "label": "Teen responsibility",
    },
}

# Sorted milestone ages for efficient lookups
_MILESTONE_AGES = sorted(MILESTONES.keys())


def _get_current_milestone(age: int) -> Optional[Dict[str, str]]:
    """Return the milestone at or just below the given age, or None."""
    best = None
    for m_age in _MILESTONE_AGES:
        if m_age <= age:
            best = (m_age, MILESTONES[m_age])
        else:
            break
    return best


def _get_next_milestone(age: int) -> Optional[tuple]:
    """Return (milestone_age, milestone_data) for the next milestone above age."""
    for m_age in _MILESTONE_AGES:
        if m_age > age:
            return (m_age, MILESTONES[m_age])
    return None


class AgeMilestoneService:
    """Detects upcoming milestones and generates age-aware context for agents."""

    def check_upcoming_milestones(
        self,
        kids: List[Dict[str, Any]],
        lookahead_days: int = 30,
    ) -> List[Dict[str, Any]]:
        """
        Check if any kids are approaching a milestone age.

        A kid is "approaching" a milestone if their next birthday would put
        them at a milestone age, and that birthday is within lookahead_days.

        Args:
            kids: List of kid dicts from the household profile.
                  Each should have at least "name" and either "age_years"
                  or "date_of_birth" (ISO format).
            lookahead_days: How far ahead to look for upcoming milestones.

        Returns:
            List of dicts with:
              - name: str
              - current_age: int
              - milestone_age: int
              - milestone_label: str
              - days_until: int
              - milestone: dict (full milestone data)
        """
        results = []
        today = date.today()

        for kid in kids:
            name = kid.get("name", "Child")
            current_age = kid.get("age_years")
            dob_str = kid.get("date_of_birth")

            if current_age is None and dob_str is None:
                continue

            # If we have a date_of_birth, compute exact days until next birthday
            if dob_str:
                try:
                    dob = date.fromisoformat(dob_str)
                except (ValueError, TypeError):
                    # Fall back to age-only logic
                    dob = None
            else:
                dob = None

            if current_age is None and dob:
                # Derive current age from DOB
                current_age = (today - dob).days // 365

            if current_age is None:
                continue

            # Determine the next milestone age
            next_ms = _get_next_milestone(current_age)
            if next_ms is None:
                continue

            milestone_age, milestone_data = next_ms

            # Calculate days until they reach the milestone age
            if dob:
                next_birthday = dob.replace(year=dob.year + milestone_age)
                try:
                    days_until = (next_birthday - today).days
                except (ValueError, OverflowError):
                    # Leap year edge case
                    next_birthday = date(
                        dob.year + milestone_age, dob.month, dob.day - 1
                    )
                    days_until = (next_birthday - today).days
            else:
                # Without DOB, estimate: if kid is (milestone_age - 1),
                # assume ~halfway through the year (183 days).
                age_diff = milestone_age - current_age
                if age_diff == 1:
                    # Could be anywhere from 1-365 days; assume ~183
                    days_until = 183
                else:
                    days_until = age_diff * 365

            if 0 < days_until <= lookahead_days:
                results.append({
                    "name": name,
                    "current_age": current_age,
                    "milestone_age": milestone_age,
                    "milestone_label": milestone_data["label"],
                    "days_until": days_until,
                    "milestone": milestone_data,
                })

        return results

    def get_age_context_for_agent(
        self,
        kids: List[Dict[str, Any]],
        agent_type: str,
    ) -> str:
        """
        Generate age-appropriate context string for agent prompts.

        Looks at each kid's current age, finds the matching (or nearest
        lower) milestone, and builds a context block the agent can use
        to tailor its output.

        Args:
            kids: List of kid dicts from household profile.
            agent_type: One of "routines", "chores", "meals",
                        "meal_planning", or other agent intent strings.

        Returns:
            Multi-line context string, or empty string if no context.
        """
        if not kids:
            return ""

        # Normalize agent_type to match milestone keys
        domain = agent_type
        if domain == "meal_planning":
            domain = "meals"
        if domain not in ("routines", "chores", "meals"):
            # For agents outside the three core domains, still provide
            # a general age summary but no domain-specific tips.
            domain = None

        lines = []
        upcoming = self.check_upcoming_milestones(kids)
        upcoming_names = {u["name"] for u in upcoming}

        for kid in kids:
            name = kid.get("name", "Child")
            age = kid.get("age_years")
            if age is None:
                continue

            ms = _get_current_milestone(age)
            if ms is None:
                # Younger than 2 — no milestone data yet
                lines.append(
                    f"- {name} (age {age}): Very young — keep expectations minimal"
                )
                continue

            ms_age, ms_data = ms
            label = ms_data["label"]

            if domain and domain in ms_data:
                tip = ms_data[domain]
                lines.append(
                    f"- {name} (age {age}, stage: {label}): {tip}"
                )
            else:
                lines.append(
                    f"- {name} (age {age}, stage: {label})"
                )

            # Add upcoming milestone note
            if name in upcoming_names:
                for u in upcoming:
                    if u["name"] == name:
                        lines.append(
                            f"  (approaching milestone: turning {u['milestone_age']} "
                            f"in ~{u['days_until']} days — {u['milestone_label']})"
                        )
                        break

        if not lines:
            return ""

        header = "AGE-ADAPTIVE CONTEXT (tailor advice to each child's developmental stage):"
        return header + "\n" + "\n".join(lines)

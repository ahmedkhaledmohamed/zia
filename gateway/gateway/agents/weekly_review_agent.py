"""
Weekly Review Agent

Generates personalized weekly summaries synthesizing the family's
activities, wins, patterns, and recommendations.

Step 4 Implementation.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy import text

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_synthesis_routed


@dataclass
class WeeklyStats:
    """Aggregated stats for the week."""
    # Routines
    routines_completed: int
    routines_total: int
    avg_bedtime: Optional[str]
    streak_days: int

    # Meals
    meals_planned: int
    meals_this_week: List[str]
    grocery_trips: int

    # Chores
    chores_completed: int
    chores_total: int

    # Overall
    week_start: datetime
    week_end: datetime


class WeeklyReviewAgent(BaseAgent):
    """
    Agent for generating weekly family review summaries.

    Analyzes the past week's data and uses an LLM to synthesize
    a personalized, encouraging review with actionable insights.
    """

    name = "weekly_review"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
        db: Session = None,
    ) -> Dict[str, Any]:
        """
        Generate the weekly review.

        Args:
            user_id: User ID
            prompt: Optional custom focus for the review
            profile: User profile data
            context: Full context with memories, etc.
            db: Database session

        Returns:
            {
                "text": str (formatted review),
                "usage": {...},
                "cost_usd": float,
                "meta": {
                    "stats": {...},
                    "week_start": str,
                    "week_end": str,
                }
            }
        """
        # Step 1: Gather week's data
        stats = self._gather_week_stats(user_id, db)

        # Step 2: Build the prompt for LLM
        system_prompt = self._build_system_prompt(profile)
        user_prompt = self._build_user_prompt(stats, profile, context, prompt)

        # Step 3: Generate review with LLM using routed synthesis
        response = run_synthesis_routed(
            intent="weekly_review",
            user_prompt=user_prompt,
            system=system_prompt,
            user_id=user_id,
            max_tokens=1000,
        )

        return {
            "text": response["text"],
            "usage": response.get("usage", {}),
            "cost_usd": response.get("cost_usd", 0),
            "meta": {
                "stats": self._stats_to_dict(stats),
                "week_start": stats.week_start.isoformat(),
                "week_end": stats.week_end.isoformat(),
            }
        }

    def _gather_week_stats(self, user_id: int, db: Session) -> WeeklyStats:
        """Gather all stats for the past week."""
        # Calculate week boundaries (Monday to Sunday)
        today = datetime.now()
        days_since_monday = today.weekday()
        week_start = (today - timedelta(days=days_since_monday + 7)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        week_end = week_start + timedelta(days=7)

        # Get routine runs
        routines = self._get_routine_runs(user_id, week_start, week_end, db)

        # Get meal artifacts
        meals = self._get_meal_data(user_id, week_start, week_end, db)

        # Get chore data
        chores = self._get_chore_data(user_id, week_start, week_end, db)

        # Get grocery sessions
        grocery_trips = self._get_grocery_trips(user_id, week_start, week_end, db)

        # Calculate streak
        streak = self._calculate_streak(user_id, db)

        return WeeklyStats(
            routines_completed=routines["completed"],
            routines_total=routines["total"],
            avg_bedtime=routines["avg_time"],
            streak_days=streak,
            meals_planned=meals["count"],
            meals_this_week=meals["meals"],
            grocery_trips=grocery_trips,
            chores_completed=chores["completed"],
            chores_total=chores["total"],
            week_start=week_start,
            week_end=week_end,
        )

    def _get_routine_runs(
        self, user_id: int, start: datetime, end: datetime, db: Session
    ) -> Dict:
        """Get routine run stats for the week."""
        if not db:
            return {"completed": 0, "total": 0, "avg_time": None}

        try:
            result = db.execute(
                text("""
                    SELECT
                        COUNT(*) FILTER (WHERE status = 'completed') as completed,
                        COUNT(*) as total,
                        AVG(EXTRACT(HOUR FROM completed_at)) as avg_hour
                    FROM routine_runs
                    WHERE user_id = :user_id
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end}
            ).first()

            avg_time = None
            if result and result[2]:
                hour = int(result[2])
                minutes = int((result[2] - hour) * 60)
                avg_time = f"{hour}:{minutes:02d}"

            return {
                "completed": result[0] if result else 0,
                "total": result[1] if result else 0,
                "avg_time": avg_time,
            }
        except Exception as e:
            print(f"Error getting routine runs: {e}")
            return {"completed": 0, "total": 0, "avg_time": None}

    def _get_meal_data(
        self, user_id: int, start: datetime, end: datetime, db: Session
    ) -> Dict:
        """Get meal plan data for the week."""
        if not db:
            return {"count": 0, "meals": []}

        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*),
                           array_agg(title) as titles
                    FROM ai_artifacts
                    WHERE user_id = :user_id
                    AND kind = 'meal_plan'
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end}
            ).first()

            meals = []
            if result and result[1]:
                meals = [m for m in result[1] if m][:5]  # Filter None and limit to 5

            return {
                "count": result[0] if result else 0,
                "meals": meals,
            }
        except Exception as e:
            print(f"Error getting meal data: {e}")
            return {"count": 0, "meals": []}

    def _get_chore_data(
        self, user_id: int, start: datetime, end: datetime, db: Session
    ) -> Dict:
        """Get chore completion data for the week."""
        if not db:
            return {"completed": 0, "total": 0}

        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM ai_artifacts
                    WHERE user_id = :user_id
                    AND kind = 'chore_schedule'
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end}
            ).first()

            count = result[0] if result else 0

            return {
                "completed": count,
                "total": count,  # Simplified - would need a chore_runs table for accuracy
            }
        except Exception as e:
            print(f"Error getting chore data: {e}")
            return {"completed": 0, "total": 0}

    def _get_grocery_trips(
        self, user_id: int, start: datetime, end: datetime, db: Session
    ) -> int:
        """Get number of completed grocery sessions."""
        if not db:
            return 0

        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM grocery_sessions
                    WHERE user_id = :user_id
                    AND status = 'completed'
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end}
            ).first()

            return result[0] if result else 0
        except Exception as e:
            print(f"Error getting grocery trips: {e}")
            return 0

    def _calculate_streak(self, user_id: int, db: Session) -> int:
        """Calculate current routine streak."""
        if not db:
            return 0

        try:
            result = db.execute(
                text("""
                    WITH daily_completions AS (
                        SELECT DATE(completed_at) as day
                        FROM routine_runs
                        WHERE user_id = :user_id
                        AND status = 'completed'
                        GROUP BY DATE(completed_at)
                        ORDER BY day DESC
                    ),
                    streaks AS (
                        SELECT day,
                               day - (ROW_NUMBER() OVER (ORDER BY day DESC))::int AS grp
                        FROM daily_completions
                    )
                    SELECT COUNT(*) as streak
                    FROM streaks
                    WHERE grp = (
                        SELECT grp FROM streaks
                        WHERE day = CURRENT_DATE OR day = CURRENT_DATE - 1
                        LIMIT 1
                    )
                """),
                {"user_id": user_id}
            ).first()

            return result[0] if result else 0
        except Exception as e:
            print(f"Error calculating streak: {e}")
            return 0

    def _build_system_prompt(self, profile: Dict) -> str:
        """Build the system prompt for the LLM."""
        household = profile.get("household", {})
        kids = household.get("kids", [])

        kid_info = ""
        if kids:
            kid_names = [k.get("name", "child") for k in kids if k.get("name")]
            if kid_names:
                kid_info = f"The family has {len(kids)} child(ren): {', '.join(kid_names)}."

        return f"""You are Zia, a warm and supportive AI family assistant. You're generating a weekly review for a family.

{kid_info}

Your tone should be:
- Encouraging and celebratory (focus on wins)
- Warm and personal (use "you" and "your family")
- Actionable (give specific, helpful suggestions)
- Concise (use bullet points, keep sections short)

Format the review with these sections:
1. 🎉 This Week's Wins (celebrate what went well)
2. 📈 Patterns & Insights (observations about the week)
3. 💡 Suggestions for Next Week (1-3 actionable tips)
4. 🔥 Streak Status (if applicable, otherwise skip)

Use emojis sparingly but effectively. Keep the total response under 400 words."""

    def _build_user_prompt(
        self, stats: WeeklyStats, profile: Dict, context: Dict, focus: str = ""
    ) -> str:
        """Build the user prompt with the week's data."""
        # Get memories for context
        memories = context.get("memories", [])
        memory_text = ""
        if memories:
            memory_text = "\n\nRelevant memories from past interactions:\n" + "\n".join(
                f"- {m}" for m in memories[:5]
            )

        focus_text = ""
        if focus:
            focus_text = f"\n\nUser requested focus area: {focus}"

        return f"""Generate a weekly review based on this data:

**Routine Stats:**
- Bedtime routines completed: {stats.routines_completed} out of {max(stats.routines_total, 7)} days
- Average bedtime: {stats.avg_bedtime or 'Not tracked'}
- Current streak: {stats.streak_days} days

**Meal Planning:**
- Meal plans created: {stats.meals_planned}
- Meals this week: {', '.join(stats.meals_this_week) if stats.meals_this_week else 'None recorded'}
- Grocery trips completed: {stats.grocery_trips}

**Chores:**
- Chore schedules created: {stats.chores_completed}

**Week:** {stats.week_start.strftime('%B %d')} - {stats.week_end.strftime('%B %d, %Y')}
{memory_text}{focus_text}

Generate a personalized, encouraging weekly review. If data is missing or limited, acknowledge it positively and encourage more usage next week."""

    def _stats_to_dict(self, stats: WeeklyStats) -> Dict:
        """Convert stats to dictionary for API response."""
        return {
            "routines_completed": stats.routines_completed,
            "routines_total": stats.routines_total,
            "avg_bedtime": stats.avg_bedtime,
            "streak_days": stats.streak_days,
            "meals_planned": stats.meals_planned,
            "meals_this_week": stats.meals_this_week,
            "grocery_trips": stats.grocery_trips,
            "chores_completed": stats.chores_completed,
            "chores_total": stats.chores_total,
        }

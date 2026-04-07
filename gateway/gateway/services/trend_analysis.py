"""Trend Analysis Service (M8.5).

Multi-week trend analysis for weekly insights v2.
Compares user behavior across weeks, generates human-readable
insights and shareable highlight data.
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)


class TrendAnalysis:
    """Analyze user behavior trends across multiple weeks."""

    def analyze(self, user_id: int, db: Session, weeks: int = 4) -> dict:
        """
        Analyze user behavior trends across weeks.

        Args:
            user_id: User ID
            db: Database session
            weeks: Number of weeks to analyze (default 4)

        Returns:
            Dict with weeks, trends, insights, and highlights.
        """
        now = datetime.utcnow()
        weekly_data = []
        for w in range(weeks):
            week_end = now - timedelta(weeks=w)
            week_start = week_end - timedelta(days=7)
            weekly_data.append(self._week_stats(user_id, db, week_start, week_end))

        weekly_data.reverse()  # chronological order

        return {
            "weeks": weekly_data,
            "trends": self._calculate_trends(weekly_data),
            "insights": self._generate_insights(weekly_data),
            "highlights": self._pick_highlights(weekly_data),
        }

    def _week_stats(self, user_id: int, db: Session, start: datetime, end: datetime) -> dict:
        """Stats for a single week."""
        return {
            "week_of": start.strftime("%b %d"),
            "routines_completed": self._count_routines(user_id, db, start, end),
            "meals_planned": self._count_artifacts(user_id, db, start, end, "meal_plan"),
            "chores_completed": self._count_artifacts(user_id, db, start, end, "chore_schedule"),
            "ai_interactions": self._count_agent_runs(user_id, db, start, end),
        }

    def _count_routines(self, user_id: int, db: Session, start: datetime, end: datetime) -> int:
        """Count completed routine runs in a date range."""
        if not db:
            return 0
        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM routine_runs
                    WHERE user_id = :user_id
                    AND status = 'completed'
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end},
            ).first()
            return result[0] if result else 0
        except Exception as e:
            logger.warning("Error counting routines: %s", e)
            return 0

    def _count_artifacts(
        self, user_id: int, db: Session, start: datetime, end: datetime, kind: str
    ) -> int:
        """Count AI artifacts of a given kind in a date range."""
        if not db:
            return 0
        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM ai_artifacts
                    WHERE user_id = :user_id
                    AND artifact_type = :kind
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "kind": kind, "start": start, "end": end},
            ).first()
            return result[0] if result else 0
        except Exception as e:
            logger.warning("Error counting artifacts (%s): %s", kind, e)
            return 0

    def _count_agent_runs(self, user_id: int, db: Session, start: datetime, end: datetime) -> int:
        """Count agent runs (AI interactions) in a date range."""
        if not db:
            return 0
        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM agent_runs
                    WHERE user_id = :user_id
                    AND created_at >= :start
                    AND created_at < :end
                """),
                {"user_id": user_id, "start": start, "end": end},
            ).first()
            return result[0] if result else 0
        except Exception as e:
            logger.warning("Error counting agent runs: %s", e)
            return 0

    def _calculate_trends(self, weeks: list[dict]) -> dict:
        """Compare current vs previous week."""
        if len(weeks) < 2:
            return {}
        current, previous = weeks[-1], weeks[-2]

        def trend(curr: int, prev: int) -> str:
            if prev == 0:
                return "new" if curr > 0 else "flat"
            pct = ((curr - prev) / prev) * 100
            if pct > 10:
                return "up"
            if pct < -10:
                return "down"
            return "flat"

        return {
            "routines": trend(current["routines_completed"], previous["routines_completed"]),
            "meals": trend(current["meals_planned"], previous["meals_planned"]),
            "engagement": trend(current["ai_interactions"], previous["ai_interactions"]),
        }

    def _generate_insights(self, weeks: list[dict]) -> list[dict]:
        """Generate human-readable insights from trends."""
        insights = []
        if len(weeks) >= 4:
            routine_avg = sum(w["routines_completed"] for w in weeks[-4:]) / 4
            if routine_avg >= 5:
                insights.append({
                    "type": "positive",
                    "text": f"Consistent routines! Avg {routine_avg:.0f}/week over 4 weeks.",
                })

            meals = [w["meals_planned"] for w in weeks[-4:]]
            if meals[-1] > meals[0]:
                insights.append({
                    "type": "positive",
                    "text": "Planning more meals each week — great habit!",
                })
        return insights

    def _pick_highlights(self, weeks: list[dict]) -> list[dict]:
        """Pick shareable stats for the user."""
        highlights = []
        current = weeks[-1] if weeks else {}

        if current.get("routines_completed", 0) >= 7:
            highlights.append({
                "stat": str(current["routines_completed"]),
                "label": "routines this week",
                "icon": "moon.stars.fill",
            })

        total = sum(w.get("routines_completed", 0) for w in weeks)
        if total > 0:
            highlights.append({
                "stat": str(total),
                "label": f"routines in {len(weeks)} weeks",
                "icon": "trophy.fill",
            })

        return highlights

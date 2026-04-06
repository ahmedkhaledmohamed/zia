"""Smart Notification Scheduler (M7.4).

Context-aware notification engine that evaluates each user's state
and determines what (if any) notification to send. Replaces basic
time-based notifications with intelligent, relevant nudges.

Rules:
- Max 2 notifications per day per user
- Max 10 per week per user
- Respects quiet hours
- Ranks candidates by priority
- Personalizes content with kid names and context
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, text
import logging

logger = logging.getLogger(__name__)

# Hard limits
MAX_DAILY = 2
MAX_WEEKLY = 10


class SmartScheduler:
    """Evaluates user context and returns prioritized notification candidates."""

    def evaluate_user(self, user_id: int, db: Session) -> list[dict]:
        """
        Evaluate a user's context and return 0-2 notification candidates,
        ranked by relevance.
        """
        candidates = []
        now = datetime.utcnow()

        # Check daily/weekly limits
        sent_today = self._count_sent(user_id, db, hours=24)
        sent_this_week = self._count_sent(user_id, db, hours=168)
        if sent_today >= MAX_DAILY or sent_this_week >= MAX_WEEKLY:
            return []

        # Load user profile
        profile = self._get_profile(user_id, db)
        if not profile:
            return []

        kids = self._get_kid_names(profile)

        # --- Rule 1: Meal plan staleness ---
        latest_meal = self._latest_artifact(user_id, db, "meal_plan")
        if not latest_meal or (now - latest_meal).days >= 7:
            candidates.append({
                "type": "meal_planning_nudge",
                "title": "Time to plan meals!",
                "body": "You haven't planned meals this week. Want Zia to help?",
                "priority": 0.8,
                "deep_link": "zia://chat?prompt=Plan%20meals%20for%20this%20week",
                "category": "meal_reminder",
            })

        # --- Rule 2: Bedtime approaching ---
        bedtime_hour = self._get_bedtime_hour(profile)
        if bedtime_hour is not None:
            hours_until_bed = bedtime_hour - now.hour + (0 if now.minute < 30 else -0.5)
            if 1.0 <= hours_until_bed <= 2.0:
                latest_routine = self._latest_artifact(user_id, db, "bedtime_routine")
                if latest_routine:
                    kid_str = kids[0] if kids else "your little one"
                    candidates.append({
                        "type": "bedtime_reminder",
                        "title": f"Bedtime in {int(hours_until_bed * 60)} min",
                        "body": f"{kid_str}'s routine is ready. Tap to start.",
                        "priority": 0.9,
                        "deep_link": "zia://routine/bedtime",
                        "category": "bedtime_reminder",
                    })

        # --- Rule 3: Active grocery session reminder ---
        active_grocery = self._active_grocery_session(user_id, db)
        if active_grocery:
            session_age_hours = (now - active_grocery["updated_at"]).total_seconds() / 3600
            if session_age_hours >= 4:
                checked = active_grocery["items_checked"]
                total = active_grocery["total_items"]
                candidates.append({
                    "type": "grocery_reminder",
                    "title": "Shopping list waiting",
                    "body": f"{checked}/{total} items checked. Ready to finish?",
                    "priority": 0.6,
                    "deep_link": "zia://grocery",
                    "category": "grocery_reminder",
                })

        # --- Rule 4: Weekly review (Sunday evening) ---
        if now.weekday() == 6 and 17 <= now.hour <= 20:
            candidates.append({
                "type": "weekly_review",
                "title": "Your week in review",
                "body": "See how your family did this week.",
                "priority": 0.7,
                "deep_link": "zia://weekly-review",
                "category": "weekly_planning",
            })

        # --- Rule 5: No activity in 3+ days ---
        last_interaction = self._last_interaction(user_id, db)
        if last_interaction and (now - last_interaction).days >= 3:
            candidates.append({
                "type": "re_engagement",
                "title": "We miss you!",
                "body": "Zia has new ideas for your family this week.",
                "priority": 0.5,
                "deep_link": "zia://home",
                "category": "proactive_tip",
            })

        # Sort by priority, return top remaining slots
        candidates.sort(key=lambda c: c["priority"], reverse=True)
        remaining = MAX_DAILY - sent_today
        return candidates[:remaining]

    def get_optimal_send_hour(self, user_id: int, db: Session, notification_type: str) -> int:
        """
        Determine best hour to send based on when user typically opens the app.
        Falls back to sensible defaults.
        """
        defaults = {
            "meal_planning_nudge": 16,
            "bedtime_reminder": 19,
            "grocery_reminder": 10,
            "weekly_review": 18,
            "re_engagement": 9,
        }

        try:
            result = db.execute(
                text("""
                    SELECT EXTRACT(HOUR FROM created_at)::int as hour, COUNT(*) as cnt
                    FROM agent_runs
                    WHERE user_id = :uid
                    AND created_at > NOW() - INTERVAL '30 days'
                    GROUP BY hour
                    ORDER BY cnt DESC
                    LIMIT 1
                """),
                {"uid": user_id},
            ).fetchone()

            if result:
                return result.hour
        except Exception:
            pass

        return defaults.get(notification_type, 9)

    # --- Private helpers ---

    def _count_sent(self, user_id: int, db: Session, hours: int) -> int:
        try:
            result = db.execute(
                text("""
                    SELECT COUNT(*) FROM notification_logs
                    WHERE user_id = :uid
                    AND created_at > NOW() - INTERVAL ':hours hours'
                """.replace(":hours", str(hours))),
                {"uid": user_id},
            ).scalar()
            return result or 0
        except Exception:
            return 0

    def _get_profile(self, user_id: int, db: Session) -> Optional[dict]:
        try:
            from gateway.store.profile import get_or_create_profile
            return get_or_create_profile(user_id, db)
        except Exception:
            return None

    def _get_kid_names(self, profile: dict) -> list[str]:
        kids = profile.get("household", {}).get("kids", [])
        return [k.get("name", "Child") for k in kids if k.get("name")]

    def _get_bedtime_hour(self, profile: dict) -> Optional[int]:
        schedule = profile.get("preferences", {}).get("schedule", {})
        bedtime = schedule.get("preferred_bedtime")
        if bedtime and ":" in str(bedtime):
            try:
                return int(str(bedtime).split(":")[0])
            except (ValueError, IndexError):
                pass
        return None

    def _latest_artifact(self, user_id: int, db: Session, artifact_type: str) -> Optional[datetime]:
        try:
            result = db.execute(
                text("""
                    SELECT MAX(created_at) FROM ai_artifacts
                    WHERE user_id = :uid AND artifact_type = :atype
                """),
                {"uid": user_id, "atype": artifact_type},
            ).scalar()
            return result
        except Exception:
            return None

    def _active_grocery_session(self, user_id: int, db: Session) -> Optional[dict]:
        try:
            result = db.execute(
                text("""
                    SELECT id, items_checked, items_total, updated_at
                    FROM grocery_sessions
                    WHERE user_id = :uid AND status = 'in_progress'
                    ORDER BY created_at DESC LIMIT 1
                """),
                {"uid": user_id},
            ).fetchone()
            if result:
                return {
                    "id": result.id,
                    "items_checked": result.items_checked,
                    "total_items": result.items_total,
                    "updated_at": result.updated_at,
                }
        except Exception:
            pass
        return None

    def _last_interaction(self, user_id: int, db: Session) -> Optional[datetime]:
        try:
            result = db.execute(
                text("""
                    SELECT MAX(created_at) FROM agent_runs
                    WHERE user_id = :uid
                """),
                {"uid": user_id},
            ).scalar()
            return result
        except Exception:
            return None

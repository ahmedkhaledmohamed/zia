"""
DailyBriefingAgent - generates personalized daily briefings.

Synthesizes:
- Today's meal plan (from saved artifacts or generates quick suggestion)
- Tonight's bedtime routine status
- Today's chores for the family
- Any special calendar events or reminders

Returns a structured briefing that can be:
1. Displayed on the Home screen
2. Sent as a push notification summary
3. Used by Siri/voice interfaces
"""
from datetime import date, datetime
from typing import Dict, Any, List, Optional

from gateway.agents.base import BaseAgent
from gateway.agents.routing import run_synthesis_routed
from gateway.store.artifacts import list_artifacts
from gateway.services.localization import get_language_instruction


class DailyBriefingAgent(BaseAgent):
    """Agent for generating personalized daily briefings."""

    name = "daily_briefing"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Generate a daily briefing for the user.

        Args:
            user_id: User ID
            prompt: Time of day hint ("morning", "evening", or empty for auto)
            profile: User profile
            context: Additional context

        Returns:
            {
                "text": str (natural language briefing),
                "usage": {...},
                "cost_usd": float,
                "meta": {
                    "briefing_type": "morning" | "evening" | "afternoon",
                    "has_meal_plan": bool,
                    "has_routine": bool,
                    "has_chores": bool,
                    "sections": {...}
                }
            }
        """
        # Determine briefing type based on time or prompt
        hour = datetime.now().hour
        if prompt.lower() in ["morning", "am"]:
            briefing_type = "morning"
        elif prompt.lower() in ["evening", "pm", "tonight"]:
            briefing_type = "evening"
        elif hour < 12:
            briefing_type = "morning"
        elif hour >= 17:
            briefing_type = "evening"
        else:
            briefing_type = "afternoon"

        # Gather data for briefing
        sections = self._gather_briefing_data(user_id, profile, briefing_type)

        # Generate natural language briefing
        synthesis_result = self._synthesize_briefing(
            user_id, profile, briefing_type, sections,
            family_knowledge=context.get("family_knowledge", ""),
            context=context,
        )

        return {
            "text": synthesis_result["text"],
            "usage": synthesis_result["usage"],
            "cost_usd": synthesis_result["cost_usd"],
            "meta": {
                "briefing_type": briefing_type,
                "has_meal_plan": sections.get("meals") is not None,
                "has_routine": sections.get("routine") is not None,
                "has_chores": sections.get("chores") is not None,
                "sections": sections,
            },
        }

    def _gather_briefing_data(
        self,
        user_id: int,
        profile: Dict[str, Any],
        briefing_type: str,
    ) -> Dict[str, Any]:
        """Gather all relevant data for the briefing."""
        sections = {}
        today = date.today()

        # 1. Get current week's meal plan (created within last 7 days)
        try:
            meal_artifacts = list_artifacts(
                user_id=user_id,
                artifact_type="meal_plan",
                limit=3
            )
            if meal_artifacts:
                latest_meal = meal_artifacts[0]
                created_at = latest_meal.get("created_at")
                is_current = self._is_artifact_current(created_at, today, max_days=7)

                if is_current:
                    sections["meals"] = {
                        "title": latest_meal.get("title", ""),
                        "plan_text": latest_meal.get("payload", {}).get("plan_text", "")[:500],
                        "created_at": latest_meal.get("created_at"),
                    }
        except Exception:
            pass

        # 2. Get bedtime routine (expires weekly to encourage variety)
        try:
            routine_artifacts = list_artifacts(
                user_id=user_id,
                artifact_type="bedtime_routine",
                limit=1
            )
            if routine_artifacts:
                latest_routine = routine_artifacts[0]
                # Check if routine is still current (created within last 7 days)
                created_at = latest_routine.get("created_at")
                is_current = self._is_artifact_current(created_at, today, max_days=7)

                if is_current:
                    sections["routine"] = {
                        "title": latest_routine.get("title", ""),
                        "plan_text": latest_routine.get("payload", {}).get("plan_text", "")[:300],
                    }
        except Exception:
            pass

        # 3. Get today's chores (schedule expires weekly + must have tasks for today)
        try:
            chore_artifacts = list_artifacts(
                user_id=user_id,
                artifact_type="chore_schedule",
                limit=1
            )
            if chore_artifacts:
                latest_chores = chore_artifacts[0]
                # Check if chore schedule is still current (created within last 7 days)
                created_at = latest_chores.get("created_at")
                is_current = self._is_artifact_current(created_at, today, max_days=7)

                if is_current:
                    payload = latest_chores.get("payload", {})
                    days = payload.get("days", [])

                    # Find today's day (match by day name)
                    day_name = today.strftime("%A")  # "Monday", "Tuesday", etc.
                    today_chores = None
                    for d in days:
                        if day_name.lower() in d.get("label", "").lower():
                            today_chores = d
                            break

                    if today_chores:
                        sections["chores"] = {
                            "day": today_chores.get("label"),
                            "tasks": today_chores.get("tasks", []),
                        }
        except Exception:
            pass

        # 4. Get household info for personalization
        household = profile.get("household", {})
        kids = household.get("kids", [])
        if kids:
            sections["kids"] = [
                {"name": k.get("name", "Child"), "age": k.get("age_years")}
                for k in kids
            ]

        # 5. Get bedtime schedule
        schedule = profile.get("schedule", {})
        bedtime = schedule.get("bedtime", {})
        if bedtime:
            is_weekend = today.weekday() >= 5
            target_bedtime = bedtime.get("weekend" if is_weekend else "weekday", "")
            if target_bedtime:
                sections["bedtime_target"] = target_bedtime

        return sections

    def _is_artifact_current(
        self,
        created_at: Any,
        today: date,
        max_days: int = 7,
    ) -> bool:
        """
        Check if an artifact is still current based on creation date.

        Args:
            created_at: Creation timestamp (string or datetime)
            today: Today's date
            max_days: Maximum age in days to consider current

        Returns:
            True if artifact was created within max_days
        """
        if not created_at:
            return False

        try:
            if isinstance(created_at, str):
                created_date = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                ).date()
            elif isinstance(created_at, datetime):
                created_date = created_at.date()
            else:
                return False

            days_old = (today - created_date).days
            return days_old <= max_days
        except (ValueError, TypeError):
            return False

    def _synthesize_briefing(
        self,
        user_id: int,
        profile: Dict[str, Any],
        briefing_type: str,
        sections: Dict[str, Any],
        family_knowledge: str = "",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate natural language briefing from gathered data."""

        today = date.today().strftime("%A, %B %d")

        # Build context string from sections
        context_parts = []

        if sections.get("meals"):
            context_parts.append(f"MEALS: {sections['meals'].get('plan_text', 'No meal plan')}")

        if sections.get("routine"):
            context_parts.append(f"BEDTIME ROUTINE: {sections['routine'].get('plan_text', 'No routine saved')}")

        if sections.get("chores"):
            chore_list = ", ".join([t.get("title", "") for t in sections["chores"].get("tasks", [])])
            context_parts.append(f"TODAY'S CHORES ({sections['chores'].get('day', 'Today')}): {chore_list}")

        if sections.get("kids"):
            kids_str = ", ".join([f"{k['name']} ({k['age']} years)" for k in sections["kids"] if k.get("age")])
            if kids_str:
                context_parts.append(f"KIDS: {kids_str}")

        if sections.get("bedtime_target"):
            context_parts.append(f"TARGET BEDTIME: {sections['bedtime_target']}")

        context_str = "\n\n".join(context_parts) if context_parts else "No plans saved yet."

        lang_instruction = get_language_instruction(context or {})
        system_prompt = f"""You are a warm, friendly parenting assistant providing a {briefing_type} briefing.

Keep it:
- Concise (3-5 sentences max for the summary)
- Warm and encouraging
- Action-oriented ("Here's what's coming up...")
- Personal (use family context if available)

If there's no data for a section, give a gentle nudge to plan.
Do NOT include any headers or bullet points in the summary - just natural flowing text.
End with one actionable suggestion or encouragement.{lang_instruction}"""

        # M4.1: Build family knowledge note
        kg_note = ""
        if family_knowledge:
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{family_knowledge}\n"

        user_prompt = f"""Today is {today}.

Generate a {briefing_type} briefing based on this family's plans:

{context_str}

Write a brief, warm summary of their day ahead (or evening ahead if evening briefing).
{kg_note}"""

        result = run_synthesis_routed(
            intent="briefing",
            user_prompt=user_prompt,
            system=system_prompt,
            user_id=user_id,
            max_tokens=300,
        )

        return result

    def generate_notification_text(
        self,
        briefing_type: str,
        sections: Dict[str, Any],
    ) -> Dict[str, str]:
        """
        Generate short notification text from briefing data.
        Returns title and body suitable for push notification.

        Note: Text should sound like a reminder, not imply content was generated.
        """
        if briefing_type == "morning":
            title = "Good Morning"

            parts = []
            if sections.get("meals"):
                parts.append("Check today's dinner plan")
            if sections.get("chores"):
                task_count = len(sections["chores"].get("tasks", []))
                if task_count > 0:
                    parts.append(f"{task_count} chores today")

            body = " · ".join(parts) if parts else "Ready to plan your day?"

        elif briefing_type == "evening":
            title = "Good Evening"

            if sections.get("bedtime_target"):
                body = f"Bedtime at {sections['bedtime_target']}"
            elif sections.get("routine"):
                body = "Time to start winding down"
            else:
                body = "Time to wind down for the night"

        else:
            # Afternoon
            title = "Afternoon Check-in"
            body = "How's the day going?"

        return {"title": title, "body": body}

"""Feedback-to-memory pipeline.

Maps feedback reason tags to actionable AI instructions and stores them
as user memories so that subsequent agent requests can incorporate them.

Each negative reason tag produces a memory with an actionable instruction
that agents inject into their prompts. Memories expire after 30 days
so the AI adapts as user preferences evolve.
"""
import datetime as dt
from typing import List, Optional

from gateway.store.profile import upsert_memory

# TTL for feedback memories (preferences evolve over time)
FEEDBACK_TTL_DAYS = 30

# Domain-specific reason tags → actionable instructions
TAG_INSTRUCTIONS = {
    # Meal Planning
    "too_complicated": "Suggest simpler recipes next time",
    "wrong_cuisine": "Vary the cuisine mix",
    "too_repetitive": "Avoid recently suggested meals",
    "too_many_carbs": "Reduce carb-heavy dishes",
    "not_kid_friendly": "Prioritize kid-friendly meals",
    "too_expensive": "Suggest budget-friendly ingredients",
    "not_enough_variety": "Include more diverse cuisines",
    "portion_too_small": "Suggest meals for larger servings",

    # Routines
    "too_long": "Create shorter routines",
    "too_short": "Add more steps to the routine",
    "not_age_appropriate": "Adjust for child's actual age",
    "too_strict": "Make routine more flexible",
    "unrealistic_timing": "Allow more time between steps",

    # Chores
    "too_many_tasks": "Suggest fewer, more focused chores",
    "unrealistic_schedule": "Spread tasks across more days",

    # Generic (existing tags)
    "not_relevant": "Make suggestions more relevant to the request",
    "ignored_preferences": "Pay closer attention to stated preferences",
    "ignored_allergies": "SAFETY: Double-check all suggestions against allergies",
    "too_simple": "Include more detail and depth",
    "already_suggested": "Avoid repeating previous suggestions",
}

# Domain-specific reason tags for the /reason-tags endpoint
DOMAIN_REASON_TAGS = {
    "meal_planning": {
        "negative": [
            "too_complicated",
            "wrong_cuisine",
            "too_repetitive",
            "too_many_carbs",
            "not_kid_friendly",
            "too_expensive",
            "not_enough_variety",
            "portion_too_small",
            "ignored_allergies",
            "ignored_preferences",
        ],
        "positive": [
            "exactly_what_i_needed",
            "great_variety",
            "perfect_for_my_family",
            "saved_me_time",
            "creative_ideas",
        ],
    },
    "routines": {
        "negative": [
            "too_long",
            "too_short",
            "not_age_appropriate",
            "too_strict",
            "unrealistic_timing",
            "not_relevant",
        ],
        "positive": [
            "exactly_what_i_needed",
            "age_appropriate",
            "perfect_for_my_family",
            "saved_me_time",
        ],
    },
    "chores": {
        "negative": [
            "too_many_tasks",
            "not_age_appropriate",
            "unrealistic_schedule",
            "too_complicated",
            "not_relevant",
        ],
        "positive": [
            "exactly_what_i_needed",
            "perfect_for_my_family",
            "saved_me_time",
            "creative_ideas",
        ],
    },
}

# Map intent names to memory key prefixes
INTENT_TO_DOMAIN = {
    "meal_planning": "meal",
    "routines": "routine",
    "chores": "chore",
    "generic": "general",
}


def process_feedback(
    user_id: int,
    signal: str,
    reason_tags: Optional[List[str]],
    target_type: Optional[str],
    comment: Optional[str],
) -> None:
    """
    Process feedback into actionable AI memories.

    For negative feedback: creates a memory per reason tag with an
    actionable instruction the agent can follow.

    For positive feedback: creates a single memory noting what worked.

    For comments: creates a memory with the raw text (truncated).

    Args:
        user_id: User ID
        signal: 'thumbs_up' or 'thumbs_down'
        reason_tags: List of reason tag strings
        target_type: Intent domain ('meal_planning', 'routines', 'chores')
        comment: Optional free-text comment
    """
    domain = INTENT_TO_DOMAIN.get(target_type or "", "general")
    today = dt.date.today().isoformat()

    if signal == "thumbs_down" and reason_tags:
        for tag in reason_tags:
            instruction = TAG_INSTRUCTIONS.get(tag)
            if not instruction:
                continue

            key = f"{domain}_negative_{tag}"
            value = f"{instruction} (feedback from {today})"

            upsert_memory(
                user_id=user_id,
                kind="feedback",
                key=key,
                value={"instruction": value, "tag": tag, "date": today},
                ttl_days=FEEDBACK_TTL_DAYS,
            )

    elif signal == "thumbs_up":
        key = f"{domain}_positive_{today}"
        upsert_memory(
            user_id=user_id,
            kind="feedback",
            key=key,
            value={"instruction": f"User liked the plan generated on {today}", "date": today},
            ttl_days=FEEDBACK_TTL_DAYS,
        )

    # Store custom comment as a separate memory
    if comment:
        truncated = comment[:200]
        key = f"{domain}_comment_{today}"
        upsert_memory(
            user_id=user_id,
            kind="feedback",
            key=key,
            value={"comment": truncated, "date": today},
            ttl_days=FEEDBACK_TTL_DAYS,
        )

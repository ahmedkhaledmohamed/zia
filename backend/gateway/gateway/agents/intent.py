"""
Intent classification for routing user prompts to specialized agents.

Uses keyword matching and simple heuristics to determine which agent
should handle a request.
"""
import os
import re
from typing import Literal, Dict, Any, Optional
from gateway.agents.llm_runtime import call_llm_chat

Intent = Literal["meal_planning", "routines", "chores", "briefing", "activities", "school", "health", "events", "travel", "generic"]


def _keyword_match(text: str, keywords: list[str]) -> bool:
    """Check if any keyword appears in text as a whole word (not a substring).

    Uses regex word boundaries so that e.g. "eat" does not match inside
    "Create" or "repeat".  Multi-word keywords like "rainy day" are matched
    as literal phrases with word boundaries on each end.
    """
    for kw in keywords:
        if re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE):
            return True
    return False


def classify_intent(prompt: str, context: Optional[Dict[str, Any]] = None) -> Intent:
    """
    Classify user intent to route to the appropriate agent.

    Args:
        prompt: User's natural language request
        context: Optional context (mode, household info, conversation_history, etc.)

    Returns:
        One of: "meal_planning", "routines", "chores", "generic"
    """
    prompt_lower = prompt.lower()

    # Check for explicit mode in context
    if context and "mode" in context:
        mode = context["mode"]
        if mode == "meals":
            return "meal_planning"
        elif mode == "routines":
            return "routines"
        elif mode == "chores":
            return "chores"
        elif mode == "briefing":
            return "briefing"
        elif mode == "activities":
            return "activities"
        elif mode == "school":
            return "school"
        elif mode == "health":
            return "health"
        elif mode == "events":
            return "events"
        elif mode == "travel":
            return "travel"
        # Otherwise fall through to keyword matching

    # Check for follow-up patterns - use previous intent from conversation history
    if context and "conversation_history" in context:
        prev_intent = _get_previous_intent(context["conversation_history"])
        if prev_intent and _is_followup_prompt(prompt_lower):
            return prev_intent

    # Briefing keywords (check first as it's specific)
    briefing_keywords = [
        "briefing", "daily", "today's plan", "what's happening",
        "my day", "summary", "overview", "what's on"
    ]
    if _keyword_match(prompt_lower, briefing_keywords):
        return "briefing"

    # Activities keywords
    activities_keywords = [
        "activity", "play", "bored", "weekend", "rainy day", "fun",
        "craft", "game", "entertainment", "what to do", "project",
        "sensory", "outdoor activity", "indoor activity"
    ]
    if _keyword_match(prompt_lower, activities_keywords):
        return "activities"

    # Health & milestone keywords
    health_keywords = [
        "milestone", "development", "on track", "should my child",
        "growth", "fever", "sick", "symptoms", "pediatrician",
        "teething", "walking", "talking", "potty training",
        "crawling", "developmental", "milestone chart",
        "cold", "cough", "rash", "vomit", "diarrhea",
        "temperature", "not feeling well", "unwell"
    ]
    if _keyword_match(prompt_lower, health_keywords):
        return "health"

    # Events & celebrations keywords
    events_keywords = [
        "birthday", "party", "celebration", "holiday", "playdate",
        "invite", "invitation", "theme", "decorations", "gift",
        "christmas", "halloween", "easter", "eid", "diwali",
        "hanukkah", "thanksgiving", "valentine", "new year",
        "baby shower", "anniversary", "gathering"
    ]
    if _keyword_match(prompt_lower, events_keywords):
        return "events"

    # School keywords (check before meals — "lunch box" should route here, not to meals)
    school_keywords = [
        "school", "lunch box", "lunchbox", "pack lunch", "homework",
        "teacher", "field trip", "backpack", "school supply",
        "back to school", "school lunch", "packed lunch"
    ]
    if _keyword_match(prompt_lower, school_keywords):
        return "school"

    # Travel keywords
    travel_keywords = [
        "travel", "trip", "flight", "flying", "road trip",
        "vacation", "packing", "airport", "hotel",
        "camping", "beach", "car ride",
        "plane", "destination", "suitcase"
    ]
    if _keyword_match(prompt_lower, travel_keywords):
        return "travel"

    # Meal planning keywords
    meal_keywords = [
        "meal", "dinner", "lunch", "breakfast", "recipe", "cook", "food",
        "grocery", "ingredient", "menu", "snack", "eat", "dish",
        "substitute", "substitution", "replacement", "instead of", "out of",
        "swap", "alternative"
    ]
    if _keyword_match(prompt_lower, meal_keywords):
        return "meal_planning"

    # Routine keywords
    routine_keywords = [
        "routine", "bedtime", "morning", "wake", "sleep",
        "habit", "ritual", "nap", "bath"
    ]
    if _keyword_match(prompt_lower, routine_keywords):
        return "routines"

    # Chores keywords
    chores_keywords = [
        "chore", "clean", "tidy", "organize", "task", "household",
        "laundry", "dishes", "vacuum", "schedule", "reminder"
    ]
    if _keyword_match(prompt_lower, chores_keywords):
        return "chores"

    # Default to generic
    return "generic"


def _get_previous_intent(conversation_history: list) -> Optional[Intent]:
    """
    Extract the most recent intent from conversation history.

    Looks at assistant messages for the intent field.

    Args:
        conversation_history: List of message dicts with role, content, intent

    Returns:
        Most recent intent or None
    """
    if not conversation_history:
        return None

    # Look through messages in reverse order for assistant message with intent
    for msg in reversed(conversation_history):
        if msg.get("role") == "assistant" and msg.get("intent"):
            intent = msg["intent"]
            # Validate intent is one of our known types
            if intent in ("meal_planning", "routines", "chores", "briefing", "activities", "school", "health", "events", "travel", "generic"):
                return intent
    return None


def _is_followup_prompt(prompt_lower: str) -> bool:
    """
    Check if a prompt appears to be a follow-up to a previous conversation.

    Follow-up prompts typically:
    - Reference "it", "that", "them", "this" without clear context
    - Use phrases like "sounds good", "add more", "what else"
    - Are short confirmations or modifications

    Args:
        prompt_lower: Lowercase user prompt

    Returns:
        True if prompt appears to be a follow-up
    """
    # Short prompts with pronouns are likely follow-ups
    followup_patterns = [
        # Confirmations
        "sounds good", "perfect", "that works", "looks good", "great",
        "yes", "ok", "okay", "sure", "yep",
        # Modifications
        "add more", "one more", "another", "what else", "any other",
        "change", "modify", "update", "swap", "replace",
        # References to previous content
        "can you", "could you", "what about", "how about",
        "tell me more", "more details", "explain",
    ]

    if any(pattern in prompt_lower for pattern in followup_patterns):
        return True

    # Check for short prompts with pronouns (likely follow-ups)
    words = prompt_lower.split()
    if len(words) <= 5:
        pronouns = ["it", "that", "them", "this", "those", "these"]
        if any(pronoun in words for pronoun in pronouns):
            return True

    return False


def classify_intent_with_llm(prompt: str, context: Optional[Dict[str, Any]] = None) -> Intent:
    """
    Classify intent using an LLM (more accurate but slower and more expensive).

    This is an alternative to keyword matching for more complex cases.

    Args:
        prompt: User's natural language request
        context: Optional context

    Returns:
        One of: "meal_planning", "routines", "generic"
    """
    model = os.getenv("MODEL_PLANNING", "openai/gpt-4o-mini")

    system = """You are an intent classifier for a parenting assistant.
Classify the user's request into one of these categories:
- meal_planning: Requests about meals, recipes, cooking, groceries, food
- routines: Requests about daily routines, bedtime, morning schedules
- chores: Requests about chores, cleaning, tidying, household tasks
- activities: Requests about activities, play ideas, entertainment, crafts, games, things to do with kids
- school: Requests about school lunches, lunch boxes, school supplies, teacher communication, field trips, homework
- health: Requests about child development milestones, sick-day guidance, growth concerns, fever, symptoms, pediatrician questions
- events: Requests about birthday parties, holidays, playdates, celebrations, invitations, party planning, gatherings
- travel: Requests about traveling with kids, packing lists, flights, road trips, vacations, camping, hotel stays
- generic: General parenting questions, advice, tips

Respond with ONLY the category name, nothing else."""

    user = f"User request: {prompt}"

    try:
        result = call_llm_chat(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=20,
            temperature=0.0,
        )

        intent_text = result["text"].strip().lower()

        if "meal" in intent_text:
            return "meal_planning"
        elif "routine" in intent_text:
            return "routines"
        elif "chore" in intent_text:
            return "chores"
        elif "activit" in intent_text:
            return "activities"
        elif "school" in intent_text:
            return "school"
        elif "health" in intent_text:
            return "health"
        elif "event" in intent_text:
            return "events"
        elif "travel" in intent_text:
            return "travel"
        else:
            return "generic"

    except Exception:
        # Fallback to keyword matching on error
        return classify_intent(prompt, context)

"""
Intent classification for routing user prompts to specialized agents.

Uses keyword matching and simple heuristics to determine which agent
should handle a request.
"""
import os
from typing import Literal, Dict, Any, Optional
from gateway.agents.llm_runtime import call_llm_chat

Intent = Literal["meal_planning", "routines", "chores", "briefing", "generic"]


def classify_intent(prompt: str, context: Optional[Dict[str, Any]] = None) -> Intent:
    """
    Classify user intent to route to the appropriate agent.

    Args:
        prompt: User's natural language request
        context: Optional context (mode, household info, etc.)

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
        # Otherwise fall through to keyword matching

    # Briefing keywords (check first as it's specific)
    briefing_keywords = [
        "briefing", "daily", "today's plan", "what's happening",
        "my day", "summary", "overview", "what's on"
    ]
    if any(kw in prompt_lower for kw in briefing_keywords):
        return "briefing"

    # Meal planning keywords
    meal_keywords = [
        "meal", "dinner", "lunch", "breakfast", "recipe", "cook", "food",
        "grocery", "ingredient", "menu", "snack", "eat", "dish"
    ]
    if any(kw in prompt_lower for kw in meal_keywords):
        return "meal_planning"

    # Routine keywords
    routine_keywords = [
        "routine", "bedtime", "morning", "wake", "sleep",
        "habit", "ritual", "nap", "bath"
    ]
    if any(kw in prompt_lower for kw in routine_keywords):
        return "routines"

    # Chores keywords
    chores_keywords = [
        "chore", "clean", "tidy", "organize", "task", "household",
        "laundry", "dishes", "vacuum", "schedule", "reminder"
    ]
    if any(kw in prompt_lower for kw in chores_keywords):
        return "chores"

    # Default to generic
    return "generic"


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
        else:
            return "generic"

    except Exception:
        # Fallback to keyword matching on error
        return classify_intent(prompt, context)

"""
Smart substitutions service for premium users.

Suggests ingredient alternatives that keep recipes working,
respecting dietary restrictions.
"""
import json
from typing import List, Optional

from gateway.agents.routing import choose_model
from gateway.agents.llm_runtime import call_llm_chat
from gateway.observability.logging import get_logger

logger = get_logger(__name__)


def get_substitutions(
    ingredient: str,
    recipe_title: str,
    recipe_ingredients: List[str],
    dietary_restrictions: Optional[List[str]] = None,
) -> List[dict]:
    """
    Get smart substitutions for an ingredient in a recipe.

    Args:
        ingredient: The ingredient to replace
        recipe_title: Title of the recipe
        recipe_ingredients: Other ingredients in the recipe
        dietary_restrictions: User's dietary restrictions

    Returns:
        List of substitution dicts with name, quantity, note
    """
    other_ingredients = [i for i in recipe_ingredients if i.lower() != ingredient.lower()]
    restrictions_text = ", ".join(dietary_restrictions) if dietary_restrictions else "none"

    system = "You are a cooking expert. Return ONLY a JSON array, no other text."
    user_prompt = f"""The user is making "{recipe_title}" but doesn't have "{ingredient}".
Other ingredients in the recipe: {', '.join(other_ingredients[:10])}
Dietary restrictions: {restrictions_text}

Suggest 3 substitutions that would work well. For each, return:
- "name": name of substitute
- "quantity": quantity adjustment (if different from original)
- "note": brief note on how it changes the dish

Return as a JSON array of objects."""

    model = choose_model("synthesis", "meal_planning", user_prompt)

    result = call_llm_chat(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=400,
        temperature=0.3,
    )

    try:
        text = result["text"].strip()
        # Handle markdown code blocks
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        substitutions = json.loads(text)
        if isinstance(substitutions, list):
            return substitutions[:3]
    except (json.JSONDecodeError, ValueError):
        logger.warning("substitutions_parse_failed", raw=result["text"][:200])

    return [{"name": "No substitution found", "quantity": "", "note": "Try checking a cooking reference."}]

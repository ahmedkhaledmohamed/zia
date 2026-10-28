"""
Smart substitutions service - M8.4

Provides offline ingredient substitution lookup from a local knowledge base,
with allergen filtering and pantry-awareness. Falls back to LLM-based
substitutions for unknown ingredients when a model is available.
"""

import json
import os
import re
from typing import Any, Dict, List, Optional

from gateway.agents.routing import choose_model
from gateway.agents.llm_runtime import call_llm_chat
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "substitutions.json")
_substitution_data: Optional[Dict[str, Any]] = None


def _load_data() -> Dict[str, Any]:
    """Load the substitutions knowledge base (cached after first read)."""
    global _substitution_data
    if _substitution_data is None:
        with open(_DATA_PATH, "r") as f:
            _substitution_data = json.load(f)
    return _substitution_data


def _normalize(name: str) -> str:
    """Normalize an ingredient name for lookup.

    'Chicken Breast' -> 'chicken_breast'
    'All-Purpose Flour' -> 'all_purpose_flour'
    """
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9\s]", "", name)
    name = re.sub(r"\s+", "_", name)
    return name


class SubstitutionService:
    """Local knowledge-base substitution engine."""

    def __init__(self):
        self.data = _load_data()

    def find_substitutions(
        self,
        ingredient: str,
        pantry: Optional[Dict[str, Any]] = None,
        allergies: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Find substitutions for an ingredient.

        Args:
            ingredient: The ingredient the user is missing.
            pantry: Optional pantry dict (``{"items": {"category": [...]}}``)
                    or flat ``{"category": [...]}``.
            allergies: Optional list of allergen strings to exclude.

        Returns:
            List of dicts: ``[{"name": ..., "in_pantry": bool, "category": str}]``
        """
        key = _normalize(ingredient)
        allergies_lower = [a.lower() for a in (allergies or [])]

        results: List[Dict[str, Any]] = []

        # Search all standard categories
        for category in ("proteins", "dairy", "pantry_staples"):
            cat_data = self.data.get(category, {})
            if key in cat_data:
                for sub_name in cat_data[key]:
                    if self._is_allergen(sub_name, allergies_lower):
                        continue
                    results.append({
                        "name": sub_name,
                        "in_pantry": False,
                        "category": category,
                    })

        # Check pantry matches
        if pantry and results:
            results = self.check_pantry_matches(results, pantry)

        return results

    def find_budget_alternative(self, ingredient: str) -> Optional[Dict[str, Any]]:
        """Return a budget-friendly alternative if one exists."""
        key = _normalize(ingredient)
        budget = self.data.get("budget_alternatives", {})
        if key in budget:
            entry = budget[key]
            return {
                "name": entry["substitute"],
                "savings": entry["savings"],
            }
        return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_allergen(substitute: str, allergies_lower: List[str]) -> bool:
        """Return True if *substitute* matches any allergen keyword."""
        sub_lower = substitute.lower()
        for allergen in allergies_lower:
            if allergen in sub_lower:
                return True
        return False

    @staticmethod
    def check_pantry_matches(
        substitutes: List[Dict[str, Any]],
        pantry: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Mark which substitutes are already in the user's pantry."""
        # Flatten pantry items into a single lowercase set
        pantry_items: set[str] = set()
        items = pantry.get("items", pantry)  # handle both nested and flat
        if isinstance(items, dict):
            for group in items.values():
                if isinstance(group, list):
                    pantry_items.update(item.lower() for item in group)

        for sub in substitutes:
            if sub["name"].lower() in pantry_items:
                sub["in_pantry"] = True

        return substitutes


# ------------------------------------------------------------------
# LLM-based fallback (unchanged from original implementation)
# ------------------------------------------------------------------


def get_substitutions(
    ingredient: str,
    recipe_title: str,
    recipe_ingredients: List[str],
    dietary_restrictions: Optional[List[str]] = None,
) -> List[dict]:
    """
    Get smart substitutions for an ingredient in a recipe via LLM.

    This is the original LLM-backed function kept for recipe-context-aware
    substitutions. For quick offline lookups, use ``SubstitutionService``.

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

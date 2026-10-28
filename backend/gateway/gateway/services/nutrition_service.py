"""
Nutrition Estimation Service — M4.5.

Uses LLM to estimate macros and calories for meal plan items.
Provides summary aggregation and dietary goal feedback.
"""
import json
import traceback
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

from gateway.agents.routing import run_planner_routed


@dataclass
class MealNutrition:
    meal_name: str
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int


def estimate_nutrition(
    plan_text: str,
    user_id: int,
) -> List[MealNutrition]:
    """
    Extract meal names from a plan and estimate nutrition via LLM.

    Args:
        plan_text: The generated meal plan text
        user_id: User ID for routing

    Returns:
        List of MealNutrition estimates
    """
    if not plan_text or len(plan_text) < 20:
        return []

    system = """You are a nutrition estimation assistant.
Given a meal plan, extract each meal and estimate calories, protein, carbs, and fat.

Rules:
- Be conservative with estimates (typical adult dinner: 400-600 cal)
- If a meal is unclear, use reasonable defaults
- Output ONLY a valid JSON array, no extra text
- Each item: {"meal_name": str, "calories": int, "protein_g": int, "carbs_g": int, "fat_g": int}"""

    user_prompt = f"""Extract each meal from this plan and estimate nutrition per serving:

{plan_text[:2000]}

Return a JSON array of nutrition estimates."""

    try:
        result = run_planner_routed(
            intent="meal_planning",
            user_prompt=user_prompt,
            system=system,
            user_id=user_id,
            max_tokens=600,
        )

        text = result.get("text", "").strip()
        # Try to extract JSON array from response
        if "[" in text:
            start = text.index("[")
            end = text.rindex("]") + 1
            text = text[start:end]

        items = json.loads(text)
        if not isinstance(items, list):
            return []

        meals = []
        for item in items:
            if not isinstance(item, dict):
                continue
            meals.append(MealNutrition(
                meal_name=item.get("meal_name", "Unknown"),
                calories=int(item.get("calories", 0)),
                protein_g=int(item.get("protein_g", 0)),
                carbs_g=int(item.get("carbs_g", 0)),
                fat_g=int(item.get("fat_g", 0)),
            ))
        return meals

    except Exception:
        traceback.print_exc()
        return []


def compute_summary(
    nutrition_list: List[MealNutrition],
    dietary_goals: Optional[List[str]] = None,
    plan_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Compute nutrition summary from a list of meal estimates.

    Args:
        nutrition_list: Per-meal nutrition estimates
        dietary_goals: Optional user dietary goals
        plan_text: Original plan text for goal feedback

    Returns:
        Summary dict with daily averages, macro percentages, balance score, feedback
    """
    if not nutrition_list:
        return {}

    total_cal = sum(m.calories for m in nutrition_list)
    total_protein = sum(m.protein_g for m in nutrition_list)
    total_carbs = sum(m.carbs_g for m in nutrition_list)
    total_fat = sum(m.fat_g for m in nutrition_list)

    num_meals = len(nutrition_list)
    # Assume roughly 1 meal per day for daily avg (plans are typically dinner plans)
    daily_avg_calories = round(total_cal / num_meals) if num_meals else 0

    # Macro percentages (calories from each: protein=4cal/g, carbs=4cal/g, fat=9cal/g)
    total_macro_cal = (total_protein * 4) + (total_carbs * 4) + (total_fat * 9)
    if total_macro_cal > 0:
        protein_pct = round((total_protein * 4) / total_macro_cal * 100)
        carbs_pct = round((total_carbs * 4) / total_macro_cal * 100)
        fat_pct = round((total_fat * 9) / total_macro_cal * 100)
    else:
        protein_pct = carbs_pct = fat_pct = 0

    # Balance score (1-5)
    balance_score = _compute_balance_score(nutrition_list, protein_pct, carbs_pct, fat_pct)

    # Dietary goal feedback
    dietary_feedback = _compute_dietary_feedback(dietary_goals, nutrition_list, plan_text)

    summary = {
        "daily_avg_calories": daily_avg_calories,
        "protein_pct": protein_pct,
        "carbs_pct": carbs_pct,
        "fat_pct": fat_pct,
        "balance_score": balance_score,
    }
    if dietary_feedback:
        summary["dietary_feedback"] = dietary_feedback

    return summary


def _compute_balance_score(
    meals: List[MealNutrition],
    protein_pct: int,
    carbs_pct: int,
    fat_pct: int,
) -> int:
    """
    Heuristic balance score (1-5).

    5: Good variety, no macro > 55%
    4: Good variety, minor imbalance
    3: Some repetition or macro skew
    2: Limited variety or significant imbalance
    1: Very repetitive or extreme macros
    """
    score = 5

    # Check macro balance — penalize if any single macro > 55%
    max_macro = max(protein_pct, carbs_pct, fat_pct)
    if max_macro > 65:
        score -= 2
    elif max_macro > 55:
        score -= 1

    # Check calorie variety — penalize if all meals very similar calories
    if len(meals) >= 3:
        cals = [m.calories for m in meals if m.calories > 0]
        if cals:
            avg_cal = sum(cals) / len(cals)
            # If std dev is very low relative to mean, meals are repetitive
            variance = sum((c - avg_cal) ** 2 for c in cals) / len(cals)
            std_dev = variance ** 0.5
            if avg_cal > 0 and (std_dev / avg_cal) < 0.05:
                score -= 1  # Very uniform = less variety

    # Check protein variety — penalize if all meals same protein range
    if len(meals) >= 3:
        unique_protein_ranges = set()
        for m in meals:
            if m.protein_g < 10:
                unique_protein_ranges.add("low")
            elif m.protein_g < 25:
                unique_protein_ranges.add("medium")
            else:
                unique_protein_ranges.add("high")
        if len(unique_protein_ranges) == 1:
            score -= 1

    return max(1, min(5, score))


def _compute_dietary_feedback(
    goals: Optional[List[str]],
    meals: List[MealNutrition],
    plan_text: Optional[str] = None,
) -> str:
    """Generate feedback based on dietary goals."""
    if not goals:
        return ""

    feedback_parts = []
    text_lower = (plan_text or "").lower()

    for goal in goals:
        if goal == "more_vegetables":
            # Count veg-related meal names
            veg_keywords = {"salad", "vegetable", "veggie", "veg", "broccoli", "spinach", "kale", "zucchini", "cauliflower", "roasted veg"}
            veg_count = sum(1 for m in meals if any(kw in m.meal_name.lower() for kw in veg_keywords))
            if veg_count < 3:
                feedback_parts.append(f"Consider {3 - veg_count} more vegetable-focused meals for your goal.")

        elif goal == "reduce_sugar":
            # Flag if plan text mentions desserts or sugary items
            sugar_keywords = {"dessert", "cake", "cookie", "ice cream", "candy", "sweet", "sugar"}
            sugar_mentions = sum(1 for kw in sugar_keywords if kw in text_lower)
            if sugar_mentions > 1:
                feedback_parts.append("This plan has some sugary items — consider lighter dessert alternatives.")

        elif goal == "higher_protein":
            avg_protein = sum(m.protein_g for m in meals) / len(meals) if meals else 0
            if avg_protein < 25:
                feedback_parts.append("Average protein per meal is modest — add lean protein (chicken, beans, eggs) to boost it.")

        elif goal == "lower_carbs":
            avg_carbs = sum(m.carbs_g for m in meals) / len(meals) if meals else 0
            if avg_carbs > 60:
                feedback_parts.append("Carbs are on the higher side — consider swapping a pasta meal for a lighter option.")

    return " ".join(feedback_parts)


def nutrition_to_dicts(meals: List[MealNutrition]) -> List[Dict[str, Any]]:
    """Convert MealNutrition list to serializable dicts."""
    return [asdict(m) for m in meals]

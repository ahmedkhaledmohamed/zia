"""
Recipe generation script for expanding the Zia recipe database.

Usage:
    python -m scripts.generate_recipes                   # Generate 500+ recipes
    python -m scripts.generate_recipes --dry-run         # Generate 1 per category (test)
    python -m scripts.generate_recipes --count 20        # Custom count per batch
    python -m scripts.generate_recipes --output path.json
"""

import argparse
import json
import os
import re
import sys
import time
from typing import List, Dict, Any

ALLOWED_TAGS = [
    "quick", "slow-cooker", "one-pot", "kid-friendly", "budget", "healthy",
    "comfort", "nut-free", "dairy-free", "gluten-free", "vegetarian", "vegan",
    "high-protein", "meal-prep-friendly",
]

CUISINES = [
    "american",
    "italian",
    "mexican",
    "asian",
    "mediterranean",
    "vegetarian",
]

MEAL_TYPES = [
    ("quick weeknight", "under 30 minutes, easy preparation"),
    ("weekend family", "30-60 minutes, more involved but rewarding"),
    ("one-pot", "everything in one pot or slow cooker, minimal cleanup"),
    ("kid-friendly", "foods kids love, simple flavors, fun presentation"),
]

DIETARY_CONSTRAINTS = [
    None,  # no constraint
    "All recipes must be nut-free (no peanuts, tree nuts, or nut oils)",
    "All recipes must be dairy-free (no milk, cheese, butter, cream)",
    "All recipes must be gluten-free (no wheat, barley, rye)",
]

GENERATION_PROMPT = """Generate {count} family-friendly dinner recipes for {cuisine} cuisine.
Style: {meal_type_desc}
{dietary_line}

Each recipe must be a JSON object with EXACTLY these fields:
- title: string (unique, descriptive name)
- ingredients: array of strings (each ingredient with quantity, e.g. "2 cups rice")
- instructions: array of strings (step-by-step, clear for beginners)
- cuisine: string (lowercase, one of: american, italian, mexican, asian, mediterranean, vegetarian)
- prep_time: string (e.g., "15 minutes")
- cook_time: string (e.g., "25 minutes")
- servings: integer (family-sized, typically 4-6)
- tags: array of strings from ONLY these options: {tags}
- dietary_notes: string (e.g., "Contains: dairy, gluten. Nut-free.")
- difficulty: string ("easy" or "medium")
- description: string (1-2 sentence appetizing description)

Requirements:
- All recipes must be suitable for families with children
- Include exact measurements in ingredients
- Instructions should be clear enough for a beginner cook
- Each recipe must have a unique, descriptive title
- Include at least 4 ingredients and 4 instruction steps per recipe

Return ONLY a valid JSON array of recipe objects. No markdown, no explanation."""


def generate_batch_llm(
    cuisine: str,
    meal_type: str,
    meal_type_desc: str,
    count: int,
    dietary: str | None = None,
) -> List[Dict[str, Any]]:
    """Generate a batch of recipes using OpenAI API."""
    try:
        from openai import OpenAI
    except ImportError:
        print("openai package not installed. Install with: pip install openai")
        sys.exit(1)

    client = OpenAI()

    dietary_line = dietary if dietary else "No specific dietary constraints for this batch."
    prompt = GENERATION_PROMPT.format(
        count=count,
        cuisine=cuisine,
        meal_type_desc=meal_type_desc,
        dietary_line=dietary_line,
        tags=", ".join(ALLOWED_TAGS),
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a professional chef and recipe writer specializing in family-friendly meals. Output only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.8,
        max_tokens=4096,
    )

    text = response.choices[0].message.content.strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    recipes = json.loads(text)
    if not isinstance(recipes, list):
        recipes = [recipes]
    return recipes


def validate_recipe(recipe: Dict[str, Any]) -> List[str]:
    """Validate a single recipe. Returns list of error messages."""
    errors = []
    required = ["title", "ingredients", "instructions", "cuisine", "prep_time",
                 "cook_time", "servings", "tags", "dietary_notes", "difficulty", "description"]

    for field in required:
        if field not in recipe:
            errors.append(f"Missing field: {field}")

    if "ingredients" in recipe and len(recipe["ingredients"]) < 3:
        errors.append(f"Too few ingredients: {len(recipe['ingredients'])}")

    if "instructions" in recipe and len(recipe["instructions"]) < 3:
        errors.append(f"Too few instructions: {len(recipe['instructions'])}")

    if "tags" in recipe:
        invalid = [t for t in recipe["tags"] if t not in ALLOWED_TAGS]
        if invalid:
            errors.append(f"Invalid tags: {invalid}")

    if "servings" in recipe:
        s = recipe["servings"]
        if not isinstance(s, int) or s < 2 or s > 8:
            errors.append(f"Invalid servings: {s}")

    if "difficulty" in recipe and recipe["difficulty"] not in ("easy", "medium"):
        errors.append(f"Invalid difficulty: {recipe['difficulty']}")

    return errors


def slugify(title: str) -> str:
    """Create a slug from recipe title for doc_id."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def deduplicate(recipes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove duplicate recipes by title (case-insensitive)."""
    seen = set()
    unique = []
    for r in recipes:
        key = r.get("title", "").lower().strip()
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def assign_ids(recipes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Assign unique IDs to recipes based on slugified titles."""
    for r in recipes:
        slug = slugify(r.get("title", "untitled"))
        r["id"] = f"exp-{slug}"
    return recipes


def main():
    parser = argparse.ArgumentParser(description="Generate recipes for Zia")
    parser.add_argument("--dry-run", action="store_true", help="Generate 1 recipe per category")
    parser.add_argument("--count", type=int, default=10, help="Recipes per batch (default: 10)")
    parser.add_argument("--output", type=str, default="gateway/data/recipes_expanded.json",
                        help="Output file path")
    args = parser.parse_args()

    count_per_batch = 1 if args.dry_run else args.count
    all_recipes: List[Dict[str, Any]] = []
    errors_total = 0

    print(f"Generating recipes: {'DRY RUN' if args.dry_run else 'FULL'}")
    print(f"  Cuisines: {len(CUISINES)}")
    print(f"  Meal types: {len(MEAL_TYPES)}")
    print(f"  Count per batch: {count_per_batch}")
    print(f"  Estimated total: ~{len(CUISINES) * len(MEAL_TYPES) * count_per_batch}")
    print()

    for cuisine in CUISINES:
        for meal_type, meal_desc in MEAL_TYPES:
            # Rotate through dietary constraints
            dietary_idx = (CUISINES.index(cuisine) + MEAL_TYPES.index((meal_type, meal_desc))) % len(DIETARY_CONSTRAINTS)
            dietary = DIETARY_CONSTRAINTS[dietary_idx]

            label = f"{cuisine}/{meal_type}"
            if dietary:
                label += f" ({dietary.split('(')[0].strip().split('must be ')[-1]})"

            print(f"  Generating: {label} x{count_per_batch}...", end=" ", flush=True)

            try:
                batch = generate_batch_llm(cuisine, meal_type, meal_desc, count_per_batch, dietary)
                valid_count = 0
                for recipe in batch:
                    recipe_errors = validate_recipe(recipe)
                    if recipe_errors:
                        errors_total += 1
                        print(f"\n    WARN: {recipe.get('title', '?')}: {recipe_errors}")
                    else:
                        all_recipes.append(recipe)
                        valid_count += 1
                print(f"{valid_count} OK")
            except Exception as e:
                print(f"ERROR: {e}")
                errors_total += 1

            # Rate limit
            time.sleep(0.5)

    # Deduplicate and assign IDs
    all_recipes = deduplicate(all_recipes)
    all_recipes = assign_ids(all_recipes)

    # Save
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(all_recipes, f, indent=2, ensure_ascii=False)

    print(f"\nDone! {len(all_recipes)} recipes saved to {args.output}")
    print(f"  Errors/warnings: {errors_total}")
    print(f"  Run validate: python -m scripts.validate_recipes {args.output}")


if __name__ == "__main__":
    main()

"""
Recipe validation script for the Zia recipe database.

Usage:
    python -m scripts.validate_recipes                                  # Validate expanded
    python -m scripts.validate_recipes gateway/data/recipes_seed.json   # Validate seed
    python -m scripts.validate_recipes --all                            # Validate all files
"""

import argparse
import json
import sys
from collections import Counter
from typing import List, Dict, Any

ALLOWED_TAGS = {
    "quick", "slow-cooker", "one-pot", "kid-friendly", "budget", "healthy",
    "comfort", "nut-free", "dairy-free", "gluten-free", "vegetarian", "vegan",
    "high-protein", "meal-prep-friendly",
    # Legacy tags from seed file
    "dinner", "lunch", "no-nuts", "protein", "omega-3",
}

ALLOWED_CUISINES = {
    "american", "italian", "mexican", "asian", "mediterranean", "vegetarian",
}

EXPANDED_REQUIRED_FIELDS = [
    "title", "ingredients", "instructions", "cuisine", "prep_time",
    "cook_time", "servings", "tags", "dietary_notes", "difficulty", "description",
]

SEED_REQUIRED_FIELDS = ["title", "ingredients", "tags"]


def validate_recipe(recipe: Dict[str, Any], strict: bool = True) -> List[str]:
    """Validate a single recipe. Returns list of error messages."""
    errors = []
    required = EXPANDED_REQUIRED_FIELDS if strict else SEED_REQUIRED_FIELDS

    for field in required:
        if field not in recipe:
            errors.append(f"Missing field: {field}")

    title = recipe.get("title", "")
    if not title or not isinstance(title, str):
        errors.append("Title must be a non-empty string")

    ingredients = recipe.get("ingredients", [])
    if not isinstance(ingredients, list):
        errors.append("Ingredients must be a list")
    elif len(ingredients) < 3:
        errors.append(f"Too few ingredients: {len(ingredients)} (min 3)")

    if strict:
        instructions = recipe.get("instructions", [])
        if not isinstance(instructions, list):
            errors.append("Instructions must be a list")
        elif len(instructions) < 3:
            errors.append(f"Too few instructions: {len(instructions)} (min 3)")

    tags = recipe.get("tags", [])
    if isinstance(tags, list):
        invalid = [t for t in tags if t not in ALLOWED_TAGS]
        if invalid:
            errors.append(f"Invalid tags: {invalid}")

    if strict:
        cuisine = recipe.get("cuisine", "")
        if cuisine and cuisine not in ALLOWED_CUISINES:
            errors.append(f"Invalid cuisine: {cuisine}")

        servings = recipe.get("servings")
        if servings is not None:
            if not isinstance(servings, int) or servings < 2 or servings > 8:
                errors.append(f"Invalid servings: {servings} (must be 2-8)")

        difficulty = recipe.get("difficulty", "")
        if difficulty and difficulty not in ("easy", "medium"):
            errors.append(f"Invalid difficulty: {difficulty}")

    return errors


def validate_file(path: str, strict: bool = True) -> Dict[str, Any]:
    """Validate a recipe file and return summary."""
    with open(path, "r", encoding="utf-8") as f:
        recipes = json.load(f)

    if not isinstance(recipes, list):
        return {"error": "File does not contain a JSON array", "path": path}

    total = len(recipes)
    errors = []
    cuisine_counts = Counter()
    tag_counts = Counter()
    difficulty_counts = Counter()
    titles_seen = set()
    duplicates = []

    for i, recipe in enumerate(recipes):
        # Check for duplicate titles
        title = recipe.get("title", "").lower().strip()
        if title in titles_seen:
            duplicates.append(title)
        titles_seen.add(title)

        # Validate
        recipe_errors = validate_recipe(recipe, strict=strict)
        if recipe_errors:
            errors.append({"index": i, "title": recipe.get("title", "?"), "errors": recipe_errors})

        # Counts
        cuisine_counts[recipe.get("cuisine", "unknown")] += 1
        difficulty_counts[recipe.get("difficulty", "unknown")] += 1
        for tag in recipe.get("tags", []):
            tag_counts[tag] += 1

    # Dietary coverage
    nut_free = sum(1 for r in recipes if "nut-free" in r.get("tags", []) or "no-nuts" in r.get("tags", []))
    dairy_free = sum(1 for r in recipes if "dairy-free" in r.get("tags", []))
    gluten_free = sum(1 for r in recipes if "gluten-free" in r.get("tags", []))
    vegetarian = sum(1 for r in recipes if "vegetarian" in r.get("tags", []) or "vegan" in r.get("tags", []))

    return {
        "path": path,
        "total": total,
        "valid": total - len(errors),
        "errors": errors,
        "duplicates": duplicates,
        "cuisine_distribution": dict(cuisine_counts.most_common()),
        "tag_distribution": dict(tag_counts.most_common()),
        "difficulty_distribution": dict(difficulty_counts.most_common()),
        "dietary_coverage": {
            "nut_free": nut_free,
            "nut_free_pct": round(nut_free / total * 100, 1) if total else 0,
            "dairy_free": dairy_free,
            "dairy_free_pct": round(dairy_free / total * 100, 1) if total else 0,
            "gluten_free": gluten_free,
            "gluten_free_pct": round(gluten_free / total * 100, 1) if total else 0,
            "vegetarian": vegetarian,
            "vegetarian_pct": round(vegetarian / total * 100, 1) if total else 0,
        },
    }


def print_report(result: Dict[str, Any]):
    """Print a human-readable validation report."""
    print(f"\n{'='*60}")
    print(f"  Recipe Validation Report: {result['path']}")
    print(f"{'='*60}")

    if "error" in result:
        print(f"  ERROR: {result['error']}")
        return

    total = result["total"]
    valid = result["valid"]
    print(f"\n  Total recipes:  {total}")
    print(f"  Valid:          {valid}")
    print(f"  Errors:         {len(result['errors'])}")
    print(f"  Duplicates:     {len(result['duplicates'])}")

    if result["errors"]:
        print(f"\n  First 5 errors:")
        for e in result["errors"][:5]:
            print(f"    [{e['index']}] {e['title']}: {', '.join(e['errors'])}")

    if result["duplicates"]:
        print(f"\n  Duplicate titles: {result['duplicates'][:5]}")

    print(f"\n  Cuisine Distribution:")
    for cuisine, count in result["cuisine_distribution"].items():
        pct = round(count / total * 100, 1) if total else 0
        print(f"    {cuisine:20s} {count:4d} ({pct}%)")

    print(f"\n  Dietary Coverage:")
    dc = result["dietary_coverage"]
    print(f"    Nut-free:     {dc['nut_free']:4d} ({dc['nut_free_pct']}%)  {'OK' if dc['nut_free_pct'] >= 60 else 'BELOW 60%'}")
    print(f"    Dairy-free:   {dc['dairy_free']:4d} ({dc['dairy_free_pct']}%)  {'OK' if dc['dairy_free_pct'] >= 30 else 'BELOW 30%'}")
    print(f"    Gluten-free:  {dc['gluten_free']:4d} ({dc['gluten_free_pct']}%)  {'OK' if dc['gluten_free_pct'] >= 25 else 'BELOW 25%'}")
    print(f"    Vegetarian:   {dc['vegetarian']:4d} ({dc['vegetarian_pct']}%)  {'OK' if dc['vegetarian_pct'] >= 20 else 'BELOW 20%'}")

    print(f"\n  Top 10 Tags:")
    for tag, count in list(result["tag_distribution"].items())[:10]:
        print(f"    {tag:20s} {count:4d}")

    status = "PASS" if len(result["errors"]) == 0 and len(result["duplicates"]) == 0 else "FAIL"
    print(f"\n  Status: {status}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="Validate Zia recipe files")
    parser.add_argument("path", nargs="?", default="gateway/data/recipes_expanded.json",
                        help="Path to recipe JSON file")
    parser.add_argument("--all", action="store_true", help="Validate both seed and expanded")
    parser.add_argument("--strict", action="store_true", default=True,
                        help="Require all expanded fields (default)")
    parser.add_argument("--lenient", action="store_true",
                        help="Only require seed fields (title, ingredients, tags)")
    args = parser.parse_args()

    strict = not args.lenient

    files = []
    if args.all:
        files = ["gateway/data/recipes_seed.json", "gateway/data/recipes_expanded.json"]
    else:
        files = [args.path]

    exit_code = 0
    for path in files:
        try:
            # Use lenient mode for seed file
            is_seed = "seed" in path
            result = validate_file(path, strict=strict and not is_seed)
            print_report(result)
            if result.get("errors") or result.get("duplicates"):
                exit_code = 1
        except FileNotFoundError:
            print(f"File not found: {path}")
            exit_code = 1
        except json.JSONDecodeError as e:
            print(f"Invalid JSON in {path}: {e}")
            exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()

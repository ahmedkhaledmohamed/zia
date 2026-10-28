#!/usr/bin/env python3
"""
Run personalization evaluation using goldset test cases.

Step 31: Tests that agents properly use profile data and memories
for personalized meal planning and bedtime routines.

Usage:
    python gateway/eval/run_personalization_eval.py
"""
import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, List


def load_goldset(goldset_path: str) -> List[Dict[str, Any]]:
    """Load test cases from JSON goldset file."""
    with open(goldset_path, 'r') as f:
        return json.load(f)


def evaluate_case(case: Dict[str, Any], judge_model: str = "gpt-4o-mini") -> Dict[str, Any]:
    """
    Evaluate a single test case.

    Note: This is a simplified version. In production, you'd call the actual
    agent with the profile/memories and get a real response. For now, we just
    show the structure.
    """
    # In a real eval, you would:
    # 1. Set up a test database session
    # 2. Create a test user with the profile from the case
    # 3. Insert the memories from the case
    # 4. Call the agent (meal_planner or routine_planner)
    # 5. Get the actual response

    # For now, we'll just validate the structure
    required_fields = ["id", "domain", "prompt", "profile", "memories", "expect"]
    for field in required_fields:
        if field not in case:
            return {
                "id": case.get("id", "unknown"),
                "status": "error",
                "error": f"Missing required field: {field}"
            }

    # Validate profile structure
    profile = case["profile"]
    if "household" not in profile:
        return {
            "id": case["id"],
            "status": "error",
            "error": "Profile missing household field"
        }

    # Validate expect structure
    expect = case["expect"]

    return {
        "id": case["id"],
        "domain": case["domain"],
        "status": "validated",
        "profile_valid": True,
        "memories_count": len(case["memories"]),
        "expect_fields": list(expect.keys())
    }


def main():
    """Run personalization evaluation."""
    # Find goldset directory
    eval_dir = Path(__file__).parent
    goldset_dir = eval_dir / "goldset"

    if not goldset_dir.exists():
        print(f"❌ Goldset directory not found: {goldset_dir}")
        return 1

    # Load test cases
    meals_cases = []
    routines_cases = []

    meals_file = goldset_dir / "personalization_meals.json"
    routines_file = goldset_dir / "personalization_routines.json"

    if meals_file.exists():
        meals_cases = load_goldset(str(meals_file))
        print(f"✓ Loaded {len(meals_cases)} meal personalization test cases")

    if routines_file.exists():
        routines_cases = load_goldset(str(routines_file))
        print(f"✓ Loaded {len(routines_cases)} routine personalization test cases")

    all_cases = meals_cases + routines_cases

    if not all_cases:
        print("❌ No test cases found")
        return 1

    print(f"\n📊 Running validation on {len(all_cases)} test cases...\n")

    # Validate all cases
    results = []
    for case in all_cases:
        result = evaluate_case(case)
        results.append(result)

        status_emoji = "✓" if result["status"] == "validated" else "✗"
        print(f"{status_emoji} {result['id']}: {result['status']}")

        if result["status"] == "error":
            print(f"   Error: {result.get('error')}")
        else:
            print(f"   Domain: {result['domain']}, Memories: {result['memories_count']}, Expect: {', '.join(result['expect_fields'])}")

    # Summary
    validated = sum(1 for r in results if r["status"] == "validated")
    errors = sum(1 for r in results if r["status"] == "error")

    print(f"\n{'='*60}")
    print(f"Summary: {validated} validated, {errors} errors")
    print(f"{'='*60}\n")

    if errors > 0:
        print("❌ Some test cases have errors")
        return 1

    print("✅ All personalization test cases validated successfully!")
    print("\nNext steps:")
    print("1. Integrate with actual agent testing (call MealPlannerAgent/RoutineAgent)")
    print("2. Use llm_judge to score actual agent outputs")
    print("3. Track scores over time to ensure personalization quality")

    return 0


if __name__ == "__main__":
    sys.exit(main())

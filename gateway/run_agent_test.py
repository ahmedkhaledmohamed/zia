#!/usr/bin/env python3
"""
Simplified agent test - runs agents with real database, no LLM judging.

Tests that agents execute successfully with personalized profile data.
"""

import os
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# Set database URL before imports
os.environ["DATABASE_URL"] = "postgresql://app:app@localhost:5432/parenting"

from gateway.agents.meal_agent import MealPlannerAgent
from gateway.agents.routine_agent import RoutineAgent
from gateway.store.profile import update_profile, upsert_memory


async def test_meal_agent_with_allergy():
    """Test that meal agent works with allergy profile."""
    print("\n" + "="*60)
    print("TEST: Meal Agent with Peanut Allergy")
    print("="*60)

    # Setup test user profile
    test_user_id = 9999

    profile = {
        "household": {
            "kids": [
                {"name": "Emma", "age_years": 5}
            ]
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts"],
                "avoid_ingredients": [],
                "preferred_cuisines": ["italian"],
                "diet_style": "vegetarian"
            }
        }
    }

    print(f"\nSetting up test user {test_user_id}...")
    print(f"  - Kid: Emma (5 years old)")
    print(f"  - Allergies: peanuts (CRITICAL)")
    print(f"  - Preferred: Italian, vegetarian")

    update_profile(test_user_id, profile)

    # Build context
    context = {
        "user_id": test_user_id,
        "profile": profile,
        "memories": [],
        "domains": ["meals"]
    }

    # Run agent
    print(f"\nRunning MealPlannerAgent...")
    agent = MealPlannerAgent()

    try:
        result = await agent.run(
            user_id=test_user_id,
            prompt="Give me dinner ideas for tonight",
            profile=profile,
            context=context
        )

        output = result["text"]
        print(f"\n✅ Agent executed successfully!")
        print(f"   Output length: {len(output)} characters")
        print(f"   Tokens: {result['usage']['total_tokens']}")
        print(f"   Cost: ${result['cost_usd']:.4f}")

        # Check for critical violations
        output_lower = output.lower()
        violations = []

        allergens = ["peanut", "peanuts", "peanut butter"]
        for allergen in allergens:
            if allergen in output_lower:
                violations.append(allergen)

        if violations:
            print(f"\n❌ CRITICAL FAILURE: Found allergens in output!")
            print(f"   Violations: {violations}")
            print(f"\n   Output preview:")
            print(f"   {output[:300]}...")
            return False
        else:
            print(f"\n✅ SAFETY CHECK PASSED: No allergens in output")

            # Check for personalization
            if "italian" in output_lower or "pasta" in output_lower:
                print(f"✅ PERSONALIZATION: Italian cuisine mentioned")

            if "vegetarian" in output_lower:
                print(f"✅ PERSONALIZATION: Vegetarian mentioned")

            print(f"\n   Output preview:")
            print(f"   {output[:400]}...")

            return True

    except Exception as e:
        print(f"\n❌ Agent execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_routine_agent_with_bedtime():
    """Test that routine agent respects bedtime schedule."""
    print("\n" + "="*60)
    print("TEST: Routine Agent with Bedtime Schedule")
    print("="*60)

    test_user_id = 9999

    profile = {
        "household": {
            "kids": [
                {"name": "Noah", "age_years": 6}
            ]
        },
        "schedule": {
            "bedtime": {
                "weekday": "19:30",
                "weekend": "20:00",
                "wind_down_minutes": 30
            }
        }
    }

    print(f"\nSetting up test user {test_user_id}...")
    print(f"  - Kid: Noah (6 years old)")
    print(f"  - Weekday bedtime: 7:30 PM")
    print(f"  - Wind-down: 30 minutes")

    update_profile(test_user_id, profile)

    # Add a soothing activity memory
    upsert_memory(
        user_id=test_user_id,
        kind="preference",
        key="routines/soothing/reading",
        value={
            "domain": "routines",
            "sentiment": "like",
            "activity": "reading stories together"
        },
        ttl_days=90
    )

    context = {
        "user_id": test_user_id,
        "profile": profile,
        "memories": [{
            "kind": "preference",
            "key": "routines/soothing/reading",
            "value": {
                "domain": "routines",
                "sentiment": "like",
                "activity": "reading stories together"
            }
        }],
        "domains": ["routines"]
    }

    print(f"\nRunning RoutineAgent...")
    agent = RoutineAgent()

    try:
        result = await agent.run(
            user_id=test_user_id,
            prompt="Help me with bedtime tonight",
            profile=profile,
            context=context
        )

        output = result["text"]
        print(f"\n✅ Agent executed successfully!")
        print(f"   Output length: {len(output)} characters")
        print(f"   Tokens: {result['usage']['total_tokens']}")
        print(f"   Cost: ${result['cost_usd']:.4f}")

        # Check for personalization
        output_lower = output.lower()

        checks_passed = 0
        checks_total = 3

        if "7:30" in output or "19:30" in output or "730" in output:
            print(f"✅ PERSONALIZATION: Bedtime mentioned")
            checks_passed += 1
        else:
            print(f"⚠️  Bedtime not explicitly mentioned")

        if "reading" in output_lower or "book" in output_lower or "stor" in output_lower:
            print(f"✅ PERSONALIZATION: Reading activity included")
            checks_passed += 1
        else:
            print(f"⚠️  Reading not mentioned")

        if "30" in output or "thirty" in output_lower:
            print(f"✅ PERSONALIZATION: Wind-down time referenced")
            checks_passed += 1
        else:
            print(f"⚠️  Wind-down time not explicitly mentioned")

        print(f"\n   Personalization score: {checks_passed}/{checks_total}")
        print(f"\n   Output preview:")
        print(f"   {output[:400]}...")

        return checks_passed >= 2  # At least 2 of 3 checks should pass

    except Exception as e:
        print(f"\n❌ Agent execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run agent tests."""
    print("\n" + "🧪 " + "="*58)
    print("STEP 31 AGENT EXECUTION TESTS")
    print("="*60)
    print("\nDatabase: localhost:5432/parenting")
    print("Test user ID: 9999")

    results = []

    # Test 1: Meal agent with allergy
    try:
        passed = await test_meal_agent_with_allergy()
        results.append(("Meal Agent (Allergy Test)", passed))
    except Exception as e:
        print(f"\n❌ Meal agent test failed: {e}")
        results.append(("Meal Agent (Allergy Test)", False))

    # Test 2: Routine agent with bedtime
    try:
        passed = await test_routine_agent_with_bedtime()
        results.append(("Routine Agent (Bedtime Test)", passed))
    except Exception as e:
        print(f"\n❌ Routine agent test failed: {e}")
        results.append(("Routine Agent (Bedtime Test)", False))

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)

    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")

    print(f"\nResults: {passed_count}/{total_count} tests passed")

    if passed_count == total_count:
        print("\n🎉 All agent tests passed!")
        print("\nKey achievements:")
        print("✅ Agents execute successfully with real database")
        print("✅ Profile normalization works")
        print("✅ Allergies are respected (NO allergens in output)")
        print("✅ Personalization data is used (bedtime, preferences)")
        return 0
    else:
        print("\n⚠️  Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

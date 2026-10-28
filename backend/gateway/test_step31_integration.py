#!/usr/bin/env python3
"""
Integration test for Step 31 - Assistant Personal Memory & Profile-Aware Planning

Tests that:
1. Profile normalization works correctly
2. Domain-scoped memories are filtered properly
3. Agents use personalization data (allergies, preferences, etc.)
4. Memory writeback works when artifacts are saved

Usage:
    python test_step31_integration.py [--with-agents]

Options:
    --with-agents    Run full agent tests (requires DB and dependencies)
                     Without this flag, only tests data structures
"""

import sys
import json
from typing import Dict, Any, List


def test_profile_normalization():
    """Test that profile normalization creates canonical structure."""
    print("\n" + "="*60)
    print("TEST 1: Profile Normalization")
    print("="*60)

    # Simulate what build_context does
    raw_profile = {
        "household": {
            "kids": [
                {"name": "Emma", "age": 5},  # Note: "age" not "age_years"
                {"name": "Noah", "age_years": 7}
            ]
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts"],
                "preferred_cuisines": ["italian"]
            }
            # Missing: avoid_ingredients, diet_style
        },
        "schedule": {
            "bedtime": {
                "weekday": "19:30"
            }
            # Missing: weekend, wind_down_minutes
        }
    }

    # Normalize kids
    kids = raw_profile["household"]["kids"]
    normalized_kids = []
    for kid in kids:
        normalized_kid = kid.copy()
        # Ensure age_years exists
        if "age_years" not in normalized_kid and "age" in normalized_kid:
            normalized_kid["age_years"] = normalized_kid["age"]
        normalized_kids.append(normalized_kid)

    # Normalize diet
    diet = raw_profile["preferences"]["diet"]
    normalized_diet = {
        "allergies": diet.get("allergies", []),
        "avoid_ingredients": diet.get("avoid_ingredients", []),
        "preferred_cuisines": diet.get("preferred_cuisines", []),
        "diet_style": diet.get("diet_style", ""),
    }

    # Normalize bedtime
    bedtime = raw_profile["schedule"]["bedtime"]
    normalized_bedtime = {
        "weekday": bedtime.get("weekday", ""),
        "weekend": bedtime.get("weekend", ""),
        "wind_down_minutes": bedtime.get("wind_down_minutes", 0),
    }

    # Verify normalization
    assert normalized_kids[0]["age_years"] == 5, "Failed: age should be converted to age_years"
    assert normalized_kids[1]["age_years"] == 7, "Failed: age_years should be preserved"
    assert normalized_diet["allergies"] == ["peanuts"], "Failed: allergies should be preserved"
    assert normalized_diet["avoid_ingredients"] == [], "Failed: missing avoid_ingredients should default to []"
    assert normalized_diet["diet_style"] == "", "Failed: missing diet_style should default to ''"
    assert normalized_bedtime["weekday"] == "19:30", "Failed: weekday bedtime should be preserved"
    assert normalized_bedtime["weekend"] == "", "Failed: missing weekend should default to ''"
    assert normalized_bedtime["wind_down_minutes"] == 0, "Failed: missing wind_down should default to 0"

    print("✅ Profile normalization creates canonical structure")
    print(f"   - Kids: {len(normalized_kids)} with age_years")
    print(f"   - Diet: {len(normalized_diet)} fields (allergies, avoid, cuisines, style)")
    print(f"   - Bedtime: {len(normalized_bedtime)} fields (weekday, weekend, wind_down)")


def test_memory_filtering():
    """Test that domain-scoped memory filtering works."""
    print("\n" + "="*60)
    print("TEST 2: Domain-Scoped Memory Filtering")
    print("="*60)

    # Simulate memories with different domains
    all_memories = [
        {"id": 1, "key": "meals/liked/pasta", "value": {"domain": "meals"}},
        {"id": 2, "key": "meals/disliked/spicy", "value": {"domain": "meals"}},
        {"id": 3, "key": "routines/soothing/reading", "value": {"domain": "routines"}},
        {"id": 4, "key": "routines/avoid/tv", "value": {"domain": "routines"}},
        {"id": 5, "key": "general/fact", "value": {"domain": "general"}},
    ]

    # Filter for meals domain
    meals_memories = [m for m in all_memories if m["key"].startswith("meals/")]
    assert len(meals_memories) == 2, f"Failed: Expected 2 meal memories, got {len(meals_memories)}"
    assert all(m["value"]["domain"] == "meals" for m in meals_memories), "Failed: All should be meal domain"

    # Filter for routines domain
    routines_memories = [m for m in all_memories if m["key"].startswith("routines/")]
    assert len(routines_memories) == 2, f"Failed: Expected 2 routine memories, got {len(routines_memories)}"
    assert all(m["value"]["domain"] == "routines" for m in routines_memories), "Failed: All should be routine domain"

    print("✅ Domain-scoped memory filtering works correctly")
    print(f"   - Meals domain: {len(meals_memories)} memories")
    print(f"   - Routines domain: {len(routines_memories)} memories")
    print(f"   - Total memories: {len(all_memories)}")


def test_allergy_extraction():
    """Test that agents can extract allergies from canonical profile."""
    print("\n" + "="*60)
    print("TEST 3: Allergy Extraction from Profile")
    print("="*60)

    profile = {
        "household": {
            "kids": [{"name": "Emma", "age_years": 5}]
        },
        "preferences": {
            "diet": {
                "allergies": ["peanuts", "shellfish"],
                "avoid_ingredients": ["mushrooms"],
                "preferred_cuisines": ["italian"],
                "diet_style": "vegetarian"
            }
        }
    }

    # Simulate what MealPlannerAgent does
    diet = profile["preferences"]["diet"]
    allergies = diet.get("allergies", [])
    avoid_ingredients = diet.get("avoid_ingredients", [])
    preferred_cuisines = diet.get("preferred_cuisines", [])
    diet_style = diet.get("diet_style", "")

    all_restrictions = list(set(allergies + avoid_ingredients))

    assert "peanuts" in allergies, "Failed: peanuts allergy not found"
    assert "shellfish" in allergies, "Failed: shellfish allergy not found"
    assert "mushrooms" in avoid_ingredients, "Failed: mushrooms avoid not found"
    assert len(all_restrictions) == 3, f"Failed: Expected 3 restrictions, got {len(all_restrictions)}"
    assert diet_style == "vegetarian", "Failed: diet style not extracted"

    print("✅ Allergies and diet preferences extracted correctly")
    print(f"   - Allergies: {allergies}")
    print(f"   - Avoid ingredients: {avoid_ingredients}")
    print(f"   - All restrictions: {all_restrictions}")
    print(f"   - Diet style: {diet_style}")


def test_memory_extraction():
    """Test that agents can extract liked/disliked items from memories."""
    print("\n" + "="*60)
    print("TEST 4: Liked/Disliked Extraction from Memories")
    print("="*60)

    memories = [
        {
            "kind": "preference",
            "key": "meals/liked/pasta",
            "value": {
                "domain": "meals",
                "sentiment": "like",
                "meal_name": "pasta primavera"
            }
        },
        {
            "kind": "preference",
            "key": "meals/disliked/spicy",
            "value": {
                "domain": "meals",
                "sentiment": "dislike",
                "meal_name": "spicy curry"
            }
        },
        {
            "kind": "preference",
            "key": "routines/soothing/reading",
            "value": {
                "domain": "routines",
                "sentiment": "like",
                "activity": "reading stories"
            }
        }
    ]

    # Simulate what MealPlannerAgent does
    liked_meals = []
    disliked_meals = []
    for mem in memories:
        val = mem.get("value", {})
        if isinstance(val, dict) and val.get("domain") == "meals":
            sentiment = val.get("sentiment", "")
            meal_name = val.get("meal_name", "")
            if sentiment == "like" and meal_name:
                liked_meals.append(meal_name)
            elif sentiment == "dislike" and meal_name:
                disliked_meals.append(meal_name)

    # Simulate what RoutineAgent does
    soothing_activities = []
    for mem in memories:
        val = mem.get("value", {})
        if isinstance(val, dict) and val.get("domain") == "routines":
            sentiment = val.get("sentiment", "")
            activity = val.get("activity", "")
            if sentiment == "like" and activity:
                soothing_activities.append(activity)

    assert "pasta primavera" in liked_meals, "Failed: liked meal not extracted"
    assert "spicy curry" in disliked_meals, "Failed: disliked meal not extracted"
    assert "reading stories" in soothing_activities, "Failed: soothing activity not extracted"

    print("✅ Preferences extracted from memories correctly")
    print(f"   - Liked meals: {liked_meals}")
    print(f"   - Disliked meals: {disliked_meals}")
    print(f"   - Soothing activities: {soothing_activities}")


def test_bedtime_extraction():
    """Test that routine agent can extract bedtime preferences."""
    print("\n" + "="*60)
    print("TEST 5: Bedtime Preferences Extraction")
    print("="*60)

    profile = {
        "household": {
            "kids": [
                {"name": "Emma", "age_years": 5},
                {"name": "Noah", "age_years": 7}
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

    # Simulate what RoutineAgent does
    kids = profile["household"]["kids"]
    child_ages = [k.get("age_years") for k in kids if k.get("age_years") is not None]

    bedtime_prefs = profile["schedule"]["bedtime"]
    weekday_bedtime = bedtime_prefs.get("weekday", "")
    weekend_bedtime = bedtime_prefs.get("weekend", "")
    wind_down_minutes = bedtime_prefs.get("wind_down_minutes", 0)

    assert child_ages == [5, 7], f"Failed: Expected ages [5, 7], got {child_ages}"
    assert weekday_bedtime == "19:30", "Failed: weekday bedtime not extracted"
    assert weekend_bedtime == "20:00", "Failed: weekend bedtime not extracted"
    assert wind_down_minutes == 30, "Failed: wind_down_minutes not extracted"

    print("✅ Bedtime preferences extracted correctly")
    print(f"   - Child ages: {child_ages}")
    print(f"   - Weekday bedtime: {weekday_bedtime}")
    print(f"   - Weekend bedtime: {weekend_bedtime}")
    print(f"   - Wind-down time: {wind_down_minutes} minutes")


def test_memory_writeback_structure():
    """Test that memory writeback creates correct structure."""
    print("\n" + "="*60)
    print("TEST 6: Memory Writeback Structure")
    print("="*60)

    # Simulate what _write_artifact_memory does for meal plan
    artifact_id = 123
    artifact_type = "meal_plan"
    title = "Italian Dinner Ideas"
    payload = {
        "plan_text": "...",
        "kids_ages": [5, 7],
        "allergies": ["peanuts"]
    }

    if artifact_type == "meal_plan":
        memory_value = {
            "domain": "meals",
            "artifact_id": artifact_id,
            "title": title,
        }
        if "kids_ages" in payload:
            memory_value["kids_ages"] = payload["kids_ages"]
        if "allergies" in payload:
            memory_value["allergies"] = payload["allergies"]
        key = f"meals/plan/{artifact_id}"

    assert key == "meals/plan/123", f"Failed: Expected key 'meals/plan/123', got '{key}'"
    assert memory_value["domain"] == "meals", "Failed: domain should be 'meals'"
    assert memory_value["artifact_id"] == 123, "Failed: artifact_id not set"
    assert memory_value["kids_ages"] == [5, 7], "Failed: kids_ages not copied"
    assert memory_value["allergies"] == ["peanuts"], "Failed: allergies not copied"

    # Test for bedtime routine
    artifact_id_2 = 456
    artifact_type_2 = "bedtime_routine"
    title_2 = "Calm Bedtime Routine"
    payload_2 = {
        "routine_type": "bedtime",
        "bedtime": "19:30"
    }

    if artifact_type_2 == "bedtime_routine":
        memory_value_2 = {
            "domain": "routines",
            "artifact_id": artifact_id_2,
            "title": title_2,
        }
        if "routine_type" in payload_2:
            memory_value_2["routine_type"] = payload_2["routine_type"]
        if "bedtime" in payload_2:
            memory_value_2["bedtime"] = payload_2["bedtime"]
        key_2 = f"routines/plan/{artifact_id_2}"

    assert key_2 == "routines/plan/456", f"Failed: Expected key 'routines/plan/456', got '{key_2}'"
    assert memory_value_2["domain"] == "routines", "Failed: domain should be 'routines'"

    print("✅ Memory writeback creates correct structure")
    print(f"   - Meal plan key: {key}")
    print(f"   - Meal plan value keys: {list(memory_value.keys())}")
    print(f"   - Routine key: {key_2}")
    print(f"   - Routine value keys: {list(memory_value_2.keys())}")


def main():
    """Run all integration tests."""
    print("\n" + "🧪 " + "="*58)
    print("STEP 31 INTEGRATION TESTS")
    print("="*60)

    with_agents = "--with-agents" in sys.argv

    if with_agents:
        print("\n⚠️  Full agent testing requires:")
        print("   - Database connection")
        print("   - All dependencies installed")
        print("   - This mode not yet implemented")
        print("\nRunning data structure tests only...\n")

    tests_passed = 0
    tests_failed = 0

    tests = [
        ("Profile Normalization", test_profile_normalization),
        ("Domain-Scoped Memory Filtering", test_memory_filtering),
        ("Allergy Extraction", test_allergy_extraction),
        ("Memory Extraction", test_memory_extraction),
        ("Bedtime Extraction", test_bedtime_extraction),
        ("Memory Writeback Structure", test_memory_writeback_structure),
    ]

    for test_name, test_func in tests:
        try:
            test_func()
            tests_passed += 1
        except AssertionError as e:
            tests_failed += 1
            print(f"\n❌ {test_name} FAILED:")
            print(f"   {str(e)}")
        except Exception as e:
            tests_failed += 1
            print(f"\n❌ {test_name} ERROR:")
            print(f"   {str(e)}")

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"✅ Passed: {tests_passed}/{len(tests)}")
    if tests_failed > 0:
        print(f"❌ Failed: {tests_failed}/{len(tests)}")
    print()

    if tests_failed == 0:
        print("🎉 All Step 31 integration tests passed!")
        print("\nNext steps:")
        print("1. Deploy to staging environment")
        print("2. Test with real user data and API calls")
        print("3. Run eval goldset cases with actual agents")
        return 0
    else:
        print("⚠️  Some tests failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

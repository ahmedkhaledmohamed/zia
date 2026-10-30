"""Plan invariants: selected recipes determine servings and shopping quantities."""

import pytest

from gateway.services.meal_plans import (
    PlanRecipe,
    PlanSelection,
    build_plan,
    legacy_grocery,
    parse_ingredient,
    recipe_is_allowed,
)


def test_cooking_step_amounts_scale_without_scaling_times_or_oven_temperature():
    candidate = recipe(ingredients=["2 cups rice", "2 eggs beaten"])
    candidate.instructions = [
        "Preheat to 350°F. Add 2 cups rice and 2 eggs. Bake 20 minutes in a 9 inch pan."
    ]
    plan = build_plan(selection(["rice"], 6), {"rice": candidate}, {}, 1, 6)
    step = plan.meals[0].instructions[0]
    assert "3 cups rice and 3 eggs" in step
    assert "350°F" in step and "20 minutes" in step and "9 inch pan" in step


def test_counted_ingredient_references_scale_once_and_vessel_capacity_stays_fixed():
    candidate = recipe(ingredients=["2 eggs", "1 eggs beaten", "1 cup milk"])
    candidate.instructions = ["Beat 3 eggs with 1 cup milk in a 2 cup mixing bowl."]
    plan = build_plan(selection(["rice"], 8), {"rice": candidate}, {}, 1, 8)
    assert plan.meals[0].instructions == ["Beat 6 eggs with 2 cup milk in a 2 cup mixing bowl."]


def test_ambiguous_packaged_amount_is_not_silently_scaled():
    candidate = recipe(ingredients=["1 (14 oz) can beans"])
    with pytest.raises(ValueError, match="verified quantity"):
        build_plan(selection(["rice"], 6), {"rice": candidate}, {}, 1, 6)


def test_instruction_only_allergen_is_excluded():
    candidate = recipe()
    candidate.instructions = ["Cook rice then serve with tahini."]
    assert not recipe_is_allowed(candidate, {"preferences": {"diet": {"allergies": ["sesame"]}}})


def test_unsupported_diet_cannot_be_silently_ignored():
    with pytest.raises(ValueError, match="cannot verify"):
        recipe_is_allowed(recipe(), {"preferences": {"diet": {"diet_style": "kosher"}}})


def test_unknown_contribution_has_one_checkable_item_with_an_unknown_total():
    recipes = {"measured": recipe("measured", ["2 eggs"]), "unknown": recipe("unknown", ["Eggs"])}
    plan = build_plan(selection(["measured", "unknown"], 4), recipes, {}, 2, 4)
    assert len(plan.groceries) == 1
    assert plan.groceries[0].quantity is None
    assert plan.groceries[0].recipe_ids == ["measured", "unknown"]


def test_plant_milk_is_not_dairy_but_its_own_allergen_still_applies():
    candidate = recipe(ingredients=["1 cup almond milk"])
    assert recipe_is_allowed(candidate, {"preferences": {"diet": {"allergies": ["milk"]}}})
    assert not recipe_is_allowed(candidate, {"preferences": {"diet": {"allergies": ["tree nuts"]}}})


def test_legacy_single_string_allergy_is_not_split_into_characters():
    assert not recipe_is_allowed(recipe(ingredients=["1 cup cheddar"]),
                                 {"preferences": {"diet": {"allergies": "milk"}}})


def test_malformed_exclusions_cannot_silently_allow_a_recipe():
    with pytest.raises(ValueError, match="need to be reviewed"):
        recipe_is_allowed(recipe(), {"preferences": {"diet": {"allergies": [42]}}})


def recipe(recipe_id="rice", ingredients=None, servings=4):
    return PlanRecipe(
        recipe_id=recipe_id, title="Rice and beans", servings=servings,
        ingredients=[parse_ingredient(s) for s in (ingredients or ["2 cups rice", "1 can beans"])],
        instructions=["Cook rice until tender, then stir in the beans and heat through."],
    )


def selection(ids, servings=6):
    return PlanSelection(meals=[{"recipe_id": i, "servings": servings} for i in ids])


def test_selected_meals_alone_determine_groceries_and_servings():
    recipes = {"rice": recipe(), "unused": recipe("unused", ["5 cups flour"])}
    plan = build_plan(selection(["rice", "rice"]), recipes, {}, 2, 6)
    assert [meal.recipe_id for meal in plan.meals] == ["rice", "rice"]
    assert plan.meals[0].ingredients[0].quantity == 3
    assert [(i.name, i.quantity, i.unit) for i in plan.groceries] == [
        ("rice", 6, "cup"), ("beans", 3, "can"),
    ]
    assert all(i.recipe_ids == ["rice"] for i in plan.groceries)
    assert "flour" not in str(plan.model_dump())
    assert legacy_grocery(plan.groceries)["aisles"]["pantry"] == ["6 cup rice", "3 can beans"]


def test_pantry_subtracts_quantities_without_assuming_presence_means_enough():
    profile = {"pantry": {"items": [
        {"name": "rice", "quantity": 1.5, "unit": "cups"},
        {"name": "beans", "quantity": 99, "unit": "g"},
    ]}}
    plan = build_plan(selection(["rice"]), {"rice": recipe()}, profile, 1, 6)
    assert [(i.name, i.quantity) for i in plan.missing_groceries] == [("rice", 1.5), ("beans", 1.5)]
    assert plan.groceries[0].quantity == 3  # Original list is unchanged.


def test_unknown_quantity_is_never_invented_or_removed_by_pantry():
    plan = build_plan(selection(["rice"], 4), {"rice": recipe(ingredients=["Salt to taste"])},
                      {"pantry": {"items": [{"name": "salt to taste", "quantity": 10}]}}, 1, 4)
    assert plan.groceries[0].quantity is None
    assert plan.missing_groceries[0].quantity is None
    assert "check quantity" in plan.groceries[0].display_text


@pytest.mark.parametrize("raw,quantity,unit,name", [
    ("1 1/2 cups rice", 1.5, "cup", "rice"),
    ("1½ cups rice", 1.5, "cup", "rice"),
    ("½ tsp cumin", 0.5, "tsp", "cumin"),
    ("2 eggs", 2, "", "eggs"),
    ("1-2 cups rice", None, "", "1-2 cups rice"),
    ("2 x 400g cans tomatoes", None, "", "2 x 400g cans tomatoes"),
    ("1 (14 oz) can beans", None, "", "1 (14 oz) can beans"),
    ("1/0 cups rice", None, "", "1/0 cups rice"),
])
def test_explicit_measurements_and_unknowns(raw, quantity, unit, name):
    parsed = parse_ingredient(raw)
    assert (parsed.quantity, parsed.unit, parsed.name) == (quantity, unit, name)


@pytest.mark.parametrize("ingredient,restriction", [
    ("1 cup parmesan", "milk"), ("2 tbsp tahini", "sesame"),
    ("1 cup tofu", "soy"), ("1 cup cashews", "tree nuts"),
    ("1 cup panko", "gluten"), ("2 eggs", "eggs"),
])
def test_restrictions_filter_ingredient_aliases(ingredient, restriction):
    profile = {"preferences": {"diet": {"allergies": [restriction]}}}
    candidate = recipe(ingredients=[ingredient])
    assert not recipe_is_allowed(candidate, profile)
    with pytest.raises(ValueError, match="exclusion"):
        build_plan(selection(["rice"], 4), {"rice": candidate}, profile, 1, 4)


def test_child_restrictions_apply_even_when_household_allergy_is_present():
    profile = {"preferences": {"diet": {"allergies": ["peanuts"]}},
               "household": {"kids": [{"dietary_restrictions": ["milk"]}]}}
    assert not recipe_is_allowed(recipe(ingredients=["1 cup cheddar"]), profile)


def test_vegetarian_does_not_accept_chicken_broth_based_on_recipe_title():
    profile = {"preferences": {"diet": {"diet_style": "vegetarian"}}}
    assert not recipe_is_allowed(recipe(ingredients=["2 cups chicken broth"]), profile)


@pytest.mark.parametrize("style", ["vegetarian", "vegan", "pescatarian"])
@pytest.mark.parametrize("ingredient", [
    "2 hot dogs", "2 hot-dogs", "2 hotdogs", "2 frankfurters", "2 bratwursts",
    "4 slices pepperoni", "2 slices salami", "1 cup chorizo", "2 sausages",
])
def test_processed_meat_cannot_become_an_actionable_meat_free_plan(style, ingredient):
    profile = {"preferences": {"diet": {"diet_style": style}}}
    candidate = recipe(ingredients=[ingredient])
    assert not recipe_is_allowed(candidate, profile)
    with pytest.raises(ValueError, match="exclusion"):
        build_plan(selection(["rice"], 4), {"rice": candidate}, profile, 1, 4)


@pytest.mark.parametrize("ingredient,short_name", [
    ("2 vegan hot dogs", "hot dogs"), ("2 vegetarian frankfurters", "frankfurters"),
    ("2 plant-based sausages", "sausages"), ("2 meat-free hotdogs", "hotdogs"),
    ("2 meatless meatballs", "meatballs"), ("2 veggie burgers", "burgers"), ("2 hot dogs (vegan)", "hot dogs"),
])
def test_explicit_plant_product_can_be_referenced_by_shorter_name_in_the_method(ingredient, short_name):
    candidate = recipe(ingredients=[ingredient, "2 hot dog buns"])
    # Match the declared product, including a singular/plural change.
    candidate.instructions = [f"Heat the {short_name} and serve in buns."]
    profile = {"preferences": {"diet": {"diet_style": "vegan"}}}
    assert recipe_is_allowed(candidate, profile)


def test_declared_plant_hot_dog_is_not_confused_with_a_new_animal_ingredient():
    candidate = recipe(ingredients=["1 vegan hot dog", "1 hot dog bun"])
    candidate.instructions = ["Heat hot dogs and place in buns."]
    profile = {"preferences": {"diet": {"diet_style": "vegetarian"}}}
    assert recipe_is_allowed(candidate, profile)
    candidate.instructions = ["Fry hot dogs in lard and serve in buns."]
    assert not recipe_is_allowed(candidate, profile)


@pytest.mark.parametrize("ingredients", [
    ["2 hot dogs"], ["2 vegan buns and hot dogs"], ["2 vegan hot dogs", "2 beef hot dogs"],
])
def test_vegetarian_title_does_not_authorize_unqualified_or_mixed_ingredients(ingredients):
    candidate = recipe(ingredients=ingredients)
    candidate.title = "Vegetarian hot dogs"
    profile = {"preferences": {"diet": {"diet_style": "vegetarian"}}}
    assert not recipe_is_allowed(candidate, profile)


@pytest.mark.parametrize("ingredient", ["2 non-vegan hot dogs", "2 not vegetarian sausages", "2 non meat-free hotdogs"])
def test_negated_plant_label_does_not_authorize_processed_meat(ingredient):
    profile = {"preferences": {"diet": {"diet_style": "vegetarian"}}}
    assert not recipe_is_allowed(recipe(ingredients=[ingredient]), profile)


@pytest.mark.parametrize("method", ["Serve with real hot dogs.", "Add regular hot dogs."])
def test_method_cannot_replace_a_declared_plant_product_with_regular_meat(method):
    candidate = recipe(ingredients=["2 vegan hot dogs"])
    candidate.instructions = [method]
    assert not recipe_is_allowed(candidate, {"preferences": {"diet": {"diet_style": "vegetarian"}}})


@pytest.mark.parametrize("restriction", ["soy", "hot dogs"])
def test_plant_label_never_clears_an_explicit_household_exclusion(restriction):
    candidate = recipe(ingredients=["2 vegan hot dogs made with soy"])
    profile = {"preferences": {"diet": {"diet_style": "vegan", "avoid_ingredients": [restriction]}}}
    assert not recipe_is_allowed(candidate, profile)


@pytest.mark.parametrize("style", ["vegetarian", "vegan", "pescatarian"])
def test_actual_catalog_corn_dogs_are_removed_from_dietary_candidates(style):
    from gateway.agents.meal_agent import _catalog, recipe_candidates

    record = _catalog()["exp-corn-dogs"]
    assert "1 lb hot dogs" in record["ingredients"]
    profile = {"preferences": {"diet": {"diet_style": style}}}
    assert recipe_candidates([{"meta": record}], profile, 4) == {}


@pytest.mark.parametrize("ids,servings,expected_days,match", [
    (["invented"], 4, 1, "outside"),
    (["rice"], 4, 2, "number"),
    (["rice"], 8, 1, "serving"),
])
def test_invalid_model_selection_never_becomes_an_actionable_plan(ids, servings, expected_days, match):
    with pytest.raises(ValueError, match=match):
        build_plan(selection(ids, servings), {"rice": recipe()}, {}, expected_days, 4)

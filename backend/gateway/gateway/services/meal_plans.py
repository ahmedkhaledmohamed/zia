"""Validated meal selections and deterministic shopping quantities.

The model selects recipe IDs; recipe content and shopping arithmetic stay in
application code. Missing measurements remain unknown rather than becoming 1.
"""

import re
from collections import defaultdict
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt

from gateway.services.profile_context import normalize_profile
from gateway.tools.groceries import _guess_aisle


class Ingredient(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    name: str = Field(min_length=1)
    quantity: PositiveFloat | None = None
    unit: str = ""
    source_text: str


class PlanRecipe(BaseModel):
    recipe_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    servings: PositiveInt
    ingredients: list[Ingredient] = Field(min_length=1)
    instructions: list[str] = Field(min_length=1)


class MealSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipe_id: str
    servings: int = Field(ge=1, le=24)


class PlanSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    meals: list[MealSelection] = Field(min_length=1, max_length=14)


class PlannedMeal(BaseModel):
    day: int = Field(ge=1, le=14)
    recipe_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    servings: int = Field(ge=1, le=24)
    ingredients: list[Ingredient] = Field(min_length=1)
    instructions: list[str] = Field(min_length=1)


class ShoppingItem(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    name: str
    quantity: PositiveFloat | None
    unit: str
    aisle: str
    recipe_ids: list[str]

    @property
    def display_text(self) -> str:
        if self.quantity is None:
            return f"{self.name} (check quantity)"
        return " ".join(x for x in [f"{self.quantity:g}", self.unit, self.name] if x)


class StructuredMealPlan(BaseModel):
    schema_version: Literal[1] = 1
    meals: list[PlannedMeal] = Field(min_length=1, max_length=14)
    groceries: list[ShoppingItem]
    missing_groceries: list[ShoppingItem]


_UNITS = {
    "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "tbsp": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "cup": "cup", "cups": "cup",
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "oz": "oz", "ounce": "oz", "ounces": "oz",
    "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
    "ml": "ml", "milliliter": "ml", "milliliters": "ml",
    "l": "l", "liter": "l", "liters": "l",
    "can": "can", "cans": "can", "clove": "clove", "cloves": "clove",
    "slice": "slice", "slices": "slice",
}
_UNICODE_FRACTIONS = {"½": "1/2", "¼": "1/4", "¾": "3/4", "⅓": "1/3", "⅔": "2/3"}
_AMOUNT = re.compile(r"^(\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)\s+(.+)$")
_NUMBER = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)"


def parse_ingredient(raw: str) -> Ingredient:
    """Read explicit measurements only; leave ranges/package sizes unparsed."""
    text = raw.strip()
    for char, replacement in _UNICODE_FRACTIONS.items():
        text = re.sub(rf"(?<=\d){char}", f" {replacement}", text)
        text = text.replace(char, replacement)
    match = _AMOUNT.fullmatch(text)
    if not match:
        return Ingredient(name=raw.strip(), source_text=raw)
    amount, rest = match.groups()
    # Do not turn '2 x 400g cans' or '1 (14 oz) can' into invented units.
    if rest.startswith(("(", "x ")) or re.match(r"^\d", rest):
        return Ingredient(name=raw.strip(), source_text=raw)
    try:
        quantity = float(sum(Fraction(part) for part in amount.split()))
    except (ValueError, ZeroDivisionError):
        return Ingredient(name=raw.strip(), source_text=raw)
    first, _, remaining = rest.partition(" ")
    unit = _UNITS.get(first.lower().rstrip("."), "")
    name = remaining if unit else rest
    if not name.strip() or quantity <= 0:
        return Ingredient(name=raw.strip(), source_text=raw)
    return Ingredient(name=name.strip(), quantity=quantity, unit=unit, source_text=raw)


def scaled_instructions(recipe: PlanRecipe, servings: int) -> list[str]:
    """Scale explicit food amounts; preserve cooking times, temperatures and pan sizes."""
    multiplier = servings / recipe.servings
    if multiplier == 1:
        return recipe.instructions
    if any(i.quantity is None and re.search(r"\d", i.source_text) for i in recipe.ingredients):
        raise ValueError("A packaged or ranged ingredient needs a verified quantity before scaling.")
    units = "|".join(sorted(_UNITS, key=len, reverse=True))
    measured = re.compile(rf"(?<![\w./-])({_NUMBER})\s+({units})\b", re.IGNORECASE)

    def replace_amount(match):
        # A vessel's capacity does not change with the recipe serving count.
        if re.match(r"\s+(?:(?:baking|measuring|mixing|serving|ovenproof)\s+)?(?:dish|pan|pot|bowl|ramekin|jug|container)\b",
                    match.string[match.end():], re.IGNORECASE):
            return match.group(0)
        amount = float(sum(Fraction(part) for part in match.group(1).split()))
        return f"{amount * multiplier:g} {match.group(2)}"

    instructions = []
    for original in recipe.instructions:
        step = original
        for char, replacement in _UNICODE_FRACTIONS.items():
            step = re.sub(rf"(?<=\d){char}", f" {replacement}", step).replace(char, replacement)
        step = measured.sub(replace_amount, step)
        # Counted ingredients have no measurement unit: '2 eggs', for example.
        # Match ingredient names, so 'bake 2 minutes' is never scaled.
        counted_names = set()
        for ingredient in recipe.ingredients:
            if ingredient.quantity is None or ingredient.unit:
                continue
            name = re.split(r"\b(?:beaten|chopped|diced|peeled|sliced|minced)\b",
                            ingredient.name, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            if not name or name.lower() in counted_names:
                continue
            counted_names.add(name.lower())
            pattern = re.compile(rf"(?<![\w./-])({_NUMBER})\s+({re.escape(name)})\b", re.IGNORECASE)
            step = pattern.sub(replace_amount, step)
        instructions.append(step)
    return instructions


# Ingredient aliases are an exclusion aid, not certification of allergen safety.
_ALLERGENS = {
    "milk": {"milk", "dairy", "butter", "cheese", "cream", "yogurt", "yoghurt", "whey",
             "casein", "cheddar", "parmesan", "mozzarella", "ghee", "ricotta"},
    "egg": {"egg", "eggs", "mayonnaise", "mayo", "albumen"},
    "peanut": {"peanut", "peanuts", "groundnut", "groundnuts"},
    "tree nut": {"almond", "almonds", "walnut", "walnuts", "cashew", "cashews", "pecan",
                 "pecans", "pistachio", "pistachios", "hazelnut", "hazelnuts", "macadamia"},
    "soy": {"soy", "soya", "tofu", "edamame", "miso", "tempeh"},
    "sesame": {"sesame", "tahini"},
    "wheat": {"wheat", "flour", "bread", "breadcrumbs", "panko", "pasta", "spaghetti",
              "macaroni", "couscous", "semolina", "tortilla", "tortillas"},
    "fish": {"fish", "salmon", "tuna", "cod", "anchovy", "anchovies", "tilapia", "haddock",
             "dashi", "worcestershire"},
    "shellfish": {"shellfish", "shrimp", "prawn", "prawns", "crab", "lobster", "clam",
                  "clams", "mussel", "mussels", "oyster", "oysters", "scallop", "scallops"},
}
_RESTRICTION_ALIASES = {
    "dairy": "milk", "dairy-free": "milk", "eggs": "egg", "peanuts": "peanut",
    "tree nuts": "tree nut", "soybean": "soy", "soybeans": "soy",
    "gluten": "wheat", "gluten-free": "wheat",
}

_MEAT_LABELS = (
    r"beef", r"pork", r"chicken", r"turkey", r"bacon", r"ham", r"sausages?",
    r"lamb", r"gelatin(?:e)?", r"lard", r"duck", r"veal", r"venison",
    r"hot[\s-]?dogs?", r"frankfurters?", r"franks", r"bratwursts?",
    r"pepperoni", r"salami", r"chorizo", r"bologna", r"pancetta", r"prosciutto",
    r"meatballs?", r"(?:ham)?burgers?",
)
_PLANT_LABEL = r"(?:vegan|vegetarian|plant[\s-]based|meatless|veggie)"


def _contains_meat(recipe: PlanRecipe) -> bool:
    """Recognize explicit substitutes without letting a title excuse meat ingredients."""
    def normalize(value):
        value = value.lower()
        # A bread shape is not itself a meat ingredient. This masking affects
        # dietary classification only; household exclusions still see raw text.
        value = re.sub(r"\b(?:hot[\s-]?dog|hamburger|burger)\s+(?:buns?|rolls?)\b", "bread rolls", value)
        value = re.sub(r"\bmeat[\s-]free\b", "plant-based", value)
        return re.sub(rf"\b(?:not|non)[\s-]+{_PLANT_LABEL}\b", "unverified", value)

    ingredients = [normalize(f"{item.name} {item.source_text}") for item in recipe.ingredients]
    references = [normalize(recipe.title), *(normalize(step) for step in recipe.instructions)]
    for label in _MEAT_LABELS:
        meat = re.compile(rf"\b(?:{label})\b")
        plant = re.compile(rf"\b{_PLANT_LABEL}\s+(?:{label})\b|\b(?:{label})\s*\({_PLANT_LABEL}\)")
        # Every occurrence of this food in the ingredient list must be an
        # explicit alternative. Mixed animal/plant options remain excluded.
        if any(meat.search(plant.sub("", value)) for value in ingredients):
            return True
        declared_plant = any(plant.search(value) for value in ingredients)
        for value in references:
            # Cooking steps may refer to the declared plant product by its
            # shorter name, but newly introduced animal ingredients still fail.
            if re.search(rf"\b(?:real|regular|unverified)\s+(?:{label})\b", value):
                return True
            if not declared_plant and meat.search(plant.sub("", value)):
                return True
    return False


def _contains(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE) is not None


def restricted_terms(profile: dict) -> set[str]:
    profile = normalize_profile(profile)
    def values(value):
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
            raise ValueError("Household exclusions need to be reviewed before planning.")
        return value

    diet = (profile.get("preferences") or {}).get("diet") or {}
    restrictions = values(diet.get("allergies")) + values(diet.get("avoid_ingredients"))
    style = str(diet.get("diet_style") or "").strip().lower()
    if style in _RESTRICTION_ALIASES or style in _ALLERGENS:
        restrictions.append(style)
    household = profile.get("household") or {}
    for child in (household.get("kids") or []) + (household.get("children") or []):
        restrictions.extend(values(child.get("dietary_restrictions")))
    terms = set()
    for restriction in restrictions:
        name = restriction.strip().lower()
        if not name:
            continue
        terms.add(name)
        canonical = _RESTRICTION_ALIASES.get(name, name)
        if canonical in {"nut", "nuts", "nut-free"}:
            terms.update(_ALLERGENS["peanut"] | _ALLERGENS["tree nut"])
        else:
            terms.update(_ALLERGENS.get(canonical, {name}))
        if name in {"gluten", "gluten-free"}:
            terms.update({"barley", "rye", "malt"})
    return terms


def recipe_is_allowed(recipe: PlanRecipe, profile: dict) -> bool:
    profile = normalize_profile(profile)
    text = " ".join([recipe.title] + [f"{i.name} {i.source_text}" for i in recipe.ingredients]
                    + recipe.instructions).lower()
    # Plant alternatives are not dairy ingredients. Keep the plant name so
    # independent nut/soy exclusions still apply; product labels remain relevant.
    text = re.sub(r"\b(coconut|almond|soy|oat|rice|cashew)\s+(milk|cream)\b", r"\1 plant drink", text)
    text = re.sub(r"\b(peanut|almond|cashew)\s+butter\b", r"\1 spread", text)
    terms = restricted_terms(profile)
    style = str(((profile.get("preferences") or {}).get("diet") or {}).get("diet_style") or "").strip().lower()
    supported = {"", "any", "none", "vegetarian", "vegan", "pescatarian"}
    if style not in supported and style not in _RESTRICTION_ALIASES and style not in _ALLERGENS:
        raise ValueError(f"The recipe collection cannot verify the dietary requirement '{style}'.")
    if style in {"vegetarian", "vegan", "pescatarian"} and _contains_meat(recipe):
        return False
    if style in {"vegetarian", "vegan"}:
        terms.update(_ALLERGENS["fish"] | _ALLERGENS["shellfish"])
    if style == "vegan":
        terms.update(_ALLERGENS["milk"] | _ALLERGENS["egg"] | {"honey"})
    return not any(_contains(text, term) for term in terms)


def build_plan(
    selection: PlanSelection, recipes: dict[str, PlanRecipe], profile: dict,
    expected_days: int, expected_servings: int,
) -> StructuredMealPlan:
    """Reject invented IDs or serving counts; derive every action from selected meals."""
    if len(selection.meals) != expected_days:
        raise ValueError("The plan does not contain the requested number of meals.")
    meals = []
    for day, selected in enumerate(selection.meals, start=1):
        recipe = recipes.get(selected.recipe_id)
        if recipe is None:
            raise ValueError("The plan selected a recipe outside the available collection.")
        if selected.servings != expected_servings:
            raise ValueError("The plan changed the requested serving count.")
        if not recipe_is_allowed(recipe, profile):
            raise ValueError("A selected recipe conflicts with a household exclusion.")
        multiplier = selected.servings / recipe.servings
        ingredients = [ingredient.model_copy(update={
            "quantity": ingredient.quantity * multiplier if ingredient.quantity is not None else None
        }) for ingredient in recipe.ingredients]
        meals.append(PlannedMeal(day=day, recipe_id=recipe.recipe_id, title=recipe.title,
                                 servings=selected.servings, ingredients=ingredients,
                                 instructions=scaled_instructions(recipe, selected.servings)))
    groceries = shopping_list(meals)
    pantry = (profile.get("pantry") or {}).get("items") or []
    return StructuredMealPlan(meals=meals, groceries=groceries,
                              missing_groceries=subtract_pantry(groceries, pantry))


def shopping_list(meals: list[PlannedMeal]) -> list[ShoppingItem]:
    # An unknown contribution makes the total unknown. Keep one actionable item
    # per name/unit rather than creating indistinguishable shopping entries.
    grouped = {}
    for meal in meals:
        for ingredient in meal.ingredients:
            name = " ".join(ingredient.name.lower().split())
            key = (name, ingredient.unit)
            if key not in grouped:
                grouped[key] = ShoppingItem(name=name, quantity=ingredient.quantity,
                                             unit=ingredient.unit, aisle=_guess_aisle(name),
                                             recipe_ids=[meal.recipe_id])
            else:
                item = grouped[key]
                if item.quantity is not None and ingredient.quantity is not None:
                    item.quantity += ingredient.quantity
                else:
                    item.quantity = None
                if meal.recipe_id not in item.recipe_ids:
                    item.recipe_ids.append(meal.recipe_id)
    return list(grouped.values())


def subtract_pantry(items: list[ShoppingItem], pantry: list[dict]) -> list[ShoppingItem]:
    """Subtract only explicit quantities with exact names and compatible units."""
    available = defaultdict(float)
    if not isinstance(pantry, list):
        return items
    for entry in pantry:
        if not isinstance(entry, dict):
            continue
        quantity = entry.get("quantity")
        if type(quantity) in (int, float) and 0 < quantity < float("inf"):
            unit = str(entry.get("unit") or "").lower()
            key = (" ".join(str(entry.get("name", "")).lower().split()), _UNITS.get(unit, unit))
            available[key] += quantity
    missing = []
    for item in items:
        key = (item.name, item.unit)
        quantity = item.quantity
        if quantity is not None:
            used = min(quantity, available[key])
            available[key] -= used
            quantity -= used
            if quantity <= 1e-9:
                continue
        missing.append(item.model_copy(update={"quantity": quantity}))
    return missing


def legacy_grocery(items: list[ShoppingItem]) -> dict:
    """Keep older clients readable while exposing structured quantities separately."""
    aisles = defaultdict(list)
    for item in items:
        aisles[item.aisle].append(item.display_text)
    return {"aisles": dict(aisles)}


def saved_plan_shopping_items(plan: StructuredMealPlan, profile: dict, use_pantry: bool) -> list[dict]:
    """Recheck saved meals against today's constraints and derive today's list."""
    for meal in plan.meals:
        recipe = PlanRecipe(recipe_id=meal.recipe_id, title=meal.title, servings=meal.servings,
                            ingredients=meal.ingredients, instructions=meal.instructions)
        if not recipe_is_allowed(recipe, profile):
            raise ValueError("This saved plan conflicts with your current household exclusions. Generate a new plan.")
    items = shopping_list(plan.meals)
    if use_pantry:
        items = subtract_pantry(items, (profile.get("pantry") or {}).get("items") or [])
    return [item.model_dump(exclude={"recipe_ids"}) for item in items]


def render_plan(plan: StructuredMealPlan) -> str:
    sections = []
    for meal in plan.meals:
        ingredients = [ShoppingItem(name=i.name, quantity=i.quantity, unit=i.unit, aisle="",
                                    recipe_ids=[meal.recipe_id]).display_text for i in meal.ingredients]
        sections.append(f"Day {meal.day}: {meal.title} — {meal.servings} servings\n"
                        + "Ingredients: " + "; ".join(ingredients) + "\n"
                        + "\n".join(f"{n}. {step}" for n, step in enumerate(meal.instructions, 1)))
    return "\n\n".join(sections)

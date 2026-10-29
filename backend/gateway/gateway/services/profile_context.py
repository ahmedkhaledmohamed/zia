"""Read legacy mobile profile fields without changing stored household data."""

from copy import deepcopy


def _object(value, label):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise TypeError(f"Review your household {label} before planning.")
    return value


def _restrictions(*values):
    combined = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise ValueError("Household exclusions need to be reviewed before planning.")
        for item in value:
            if item.strip() and item.casefold() not in {v.casefold() for v in combined}:
                combined.append(item)
    return combined


def normalize_profile(profile: dict) -> dict:
    """Canonicalize read context; retain every explicit exclusion from either shape."""
    result = deepcopy(profile)
    household = _object(result.get("household"), "members")
    kids = household.get("kids", household.get("children", []))
    if not isinstance(kids, list) or any(not isinstance(kid, dict) for kid in kids):
        raise ValueError("Review your household children before planning.")
    for kid in kids:
        if "age_years" not in kid and "age" in kid:
            kid["age_years"] = kid["age"]
    household["kids"] = kids
    result["household"] = household

    preferences = _object(result.get("preferences"), "preferences")
    diet = _object(preferences.get("diet"), "diet")
    for key in ("allergies", "avoid_ingredients"):
        diet[key] = _restrictions(diet.get(key), preferences.get(key))
    for key, default in (("preferred_cuisines", []), ("diet_style", "")):
        if key not in diet:
            diet[key] = preferences.get(key, default)
    preferences["diet"] = diet
    result["preferences"] = preferences

    schedule = _object(result.get("schedule"), "schedule")
    bedtime = _object(schedule.get("bedtime"), "bedtime")
    for key in ("weekday", "weekend"):
        if key not in bedtime:
            bedtime[key] = schedule.get(f"{key}_bedtime", "")
    bedtime.setdefault("wind_down_minutes", 0)
    schedule["bedtime"] = bedtime
    result["schedule"] = schedule
    return result


def household_servings(household: dict) -> int:
    adults = household.get("adults")
    if adults is None:
        adult_count = 0
    elif type(adults) is int and 0 <= adults <= 24:
        adult_count = adults
    elif isinstance(adults, list) and all(isinstance(adult, dict) for adult in adults):
        adult_count = len(adults)
    else:
        raise ValueError("Review your household adult count before planning.")
    kids = household.get("kids", household.get("children", []))
    if not isinstance(kids, list) or any(not isinstance(kid, dict) for kid in kids):
        raise ValueError("Review your household children before planning.")
    return adult_count + len(kids)

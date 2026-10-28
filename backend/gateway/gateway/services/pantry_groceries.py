"""Pantry-aware grocery list service.

Computes what items are missing from a grocery list based on pantry contents.
"""
from typing import Dict, List, Any, Optional
import re


def normalize_item_name(name: str) -> str:
    """Normalize item name for comparison."""
    # Remove common words and standardize
    name = name.lower().strip()
    # Remove common measurement words
    name = re.sub(r'\b(fresh|frozen|organic|whole|sliced|diced|chopped)\b', '', name)
    # Remove extra spaces
    name = ' '.join(name.split())
    return name


def item_in_pantry(item: str, pantry_items: List[Dict[str, Any]]) -> bool:
    """Check if an item is in the pantry (fuzzy match)."""
    normalized_item = normalize_item_name(item)

    for pantry_item in pantry_items:
        pantry_name = normalize_item_name(pantry_item.get("name", ""))

        # Check for exact match
        if normalized_item == pantry_name:
            return True

        # Check if one contains the other (e.g., "pasta" in "whole wheat pasta")
        if normalized_item in pantry_name or pantry_name in normalized_item:
            return True

        # Check for common variations
        # e.g., "tomatoes" vs "tomato", "yogurt" vs "yoghurt"
        if normalized_item.rstrip('s') == pantry_name.rstrip('s'):
            return True

    return False


def compute_missing_items(
    pantry: Dict[str, Any],
    grocery_list: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compute what items are missing from a grocery list based on pantry contents.

    Args:
        pantry: Pantry data with {"items": [{"name": str, "quantity": float, "unit": str}, ...]}
        grocery_list: Grocery list with {"aisles": {"produce": [...], "dairy": [...], ...}}

    Returns:
        Filtered grocery list containing only items not in pantry
    """
    # Handle empty or malformed inputs
    if not pantry or not isinstance(pantry, dict):
        return grocery_list

    pantry_items = pantry.get("items", [])
    if not pantry_items:
        return grocery_list

    if not grocery_list or not isinstance(grocery_list, dict):
        return grocery_list

    aisles = grocery_list.get("aisles", {})
    if not aisles:
        return grocery_list

    # Build the missing items list
    missing_grocery = {"aisles": {}}
    items_filtered = []

    for aisle, items in aisles.items():
        if not isinstance(items, list):
            # Keep malformed data as-is
            missing_grocery["aisles"][aisle] = items
            continue

        missing_items = []
        for item in items:
            if not item_in_pantry(item, pantry_items):
                missing_items.append(item)
            else:
                items_filtered.append(item)

        # Only include aisle if it has missing items
        if missing_items:
            missing_grocery["aisles"][aisle] = missing_items

    # Add metadata about filtering
    missing_grocery["_meta"] = {
        "pantry_filtered": True,
        "items_removed": items_filtered,
        "items_removed_count": len(items_filtered)
    }

    return missing_grocery


def get_pantry_items_list(pantry: Dict[str, Any]) -> List[str]:
    """Get a simple list of pantry item names for display."""
    if not pantry or not isinstance(pantry, dict):
        return []

    items = pantry.get("items", [])
    return [item.get("name", "") for item in items if item.get("name")]
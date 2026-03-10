"""Instacart integration service — M5.4.

Formats grocery items into Instacart-compatible URLs with affiliate tracking.
"""
import os
import re
from urllib.parse import quote_plus, urlencode


INSTACART_BASE_URL = "https://www.instacart.com/store/search"


def _clean_item_name(name: str) -> str:
    """Strip quantity/unit prefixes that sometimes leak into item names."""
    # Remove leading quantities like "2 lbs", "1/2 cup", "3x"
    cleaned = re.sub(r"^[\d½¼¾⅓⅔/]+\s*(oz|lb|lbs|cup|cups|tsp|tbsp|gallon|loaf|bunch|bag|can|pkg|x)\b\s*", "", name, flags=re.IGNORECASE)
    return cleaned.strip() or name.strip()


def build_search_query(name: str, quantity: str | None = None) -> str:
    """Build a search-friendly query string for an Instacart item."""
    clean = _clean_item_name(name)
    # For simple quantities like "1 gallon", append to help Instacart surface the right size
    if quantity:
        q = quantity.strip().lower()
        # Only append quantity if it adds useful size info (not just "1" or "2")
        if not re.match(r"^\d+$", q):
            return f"{clean} {q}"
    return clean


def get_affiliate_params() -> dict:
    """Return affiliate tracking query parameters from environment."""
    affiliate_id = os.getenv("INSTACART_AFFILIATE_ID", "")
    raw_params = os.getenv("INSTACART_AFFILIATE_PARAMS", "")

    params = {}
    if affiliate_id:
        params["ref"] = affiliate_id
    if raw_params:
        for pair in raw_params.split("&"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                params[k.strip()] = v.strip()

    # Always add UTM for internal tracking
    params.setdefault("utm_source", "zia")
    params.setdefault("utm_medium", "app")
    params.setdefault("utm_campaign", "grocery")

    return params


def build_instacart_url(items: list[dict]) -> str:
    """Build an Instacart search URL for the first item with affiliate params.

    Instacart doesn't support multi-item cart URLs publicly, so we link
    to a search for the full list term or the first item as an entry point.
    """
    affiliate = get_affiliate_params()

    if items:
        first_query = build_search_query(items[0].get("name", ""), items[0].get("quantity"))
        params = {"search": first_query, **affiliate}
    else:
        params = {**affiliate}

    return f"{INSTACART_BASE_URL}?{urlencode(params, quote_via=quote_plus)}"


def format_items_for_instacart(items: list[dict]) -> list[dict]:
    """Map each grocery item to a search query for Instacart."""
    formatted = []
    for item in items:
        name = item.get("name", "")
        quantity = item.get("quantity", "")
        formatted.append({
            "name": name,
            "quantity": quantity,
            "category": item.get("category", item.get("aisle", "Other")),
            "instacart_search_query": build_search_query(name, quantity),
        })
    return formatted


def build_fallback_share_text(items: list[dict]) -> str:
    """Generate plain-text grocery list for copy/share fallback."""
    lines = []
    for item in items:
        name = item.get("name", "")
        quantity = item.get("quantity", "")
        if quantity:
            lines.append(f"{name} — {quantity}")
        else:
            lines.append(name)
    return "\n".join(lines)

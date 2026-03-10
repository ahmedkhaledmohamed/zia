"""Share text formatting for artifacts.

M3.3: Formats meal plans, grocery lists, and routines into shareable
plain text with a "Powered by Zia" footer. Used by the iOS share sheet
and the /artifacts/{id}/share endpoint.
"""
from typing import Dict, Any, List, Optional

APP_FOOTER = "\nPlanned with Zia — AI Family Meal Planner\nDownload: https://zia-app.com"
APP_FOOTER_SHORT = "\nMade with Zia — zia-app.com"
APP_FOOTER_ROUTINE = "\nCreated with Zia — AI Family Assistant\nhttps://zia-app.com"

# M3.5: Spanish footers
APP_FOOTER_ES = "\nPlanificado con Zia — Planificador Familiar con IA\nDescargar: https://zia-app.com"
APP_FOOTER_SHORT_ES = "\nHecho con Zia — zia-app.com"
APP_FOOTER_ROUTINE_ES = "\nCreado con Zia — Asistente Familiar con IA\nhttps://zia-app.com"


def _footer(base: str, lang: str = "en") -> str:
    """Return the appropriate footer for the given language."""
    if lang.startswith("es"):
        return {
            APP_FOOTER: APP_FOOTER_ES,
            APP_FOOTER_SHORT: APP_FOOTER_SHORT_ES,
            APP_FOOTER_ROUTINE: APP_FOOTER_ROUTINE_ES,
        }.get(base, base)
    return base


def format_meal_plan(title: str, payload: Dict[str, Any], lang: str = "en") -> str:
    """Format a meal plan artifact as shareable text."""
    lines = [f"🍽️ {title}", ""]

    # Try to extract structured meal data
    plan_text = payload.get("plan_text", "")
    meals = payload.get("meals", [])
    grocery = payload.get("grocery", {})

    if meals:
        for meal in meals:
            day = meal.get("day", "")
            name = meal.get("name", meal.get("title", ""))
            if day and name:
                lines.append(f"{day}: {name}")
            elif name:
                lines.append(f"• {name}")
    elif plan_text:
        # Fall back to raw plan text (truncated for sharing)
        text = plan_text.strip()
        if len(text) > 800:
            text = text[:800] + "..."
        lines.append(text)

    # Add grocery list if present
    aisles = grocery.get("aisles", {}) if isinstance(grocery, dict) else {}
    grocery_label = "📝 Lista de compras:" if lang.startswith("es") else "📝 Grocery List:"
    if aisles:
        lines.append("")
        lines.append(grocery_label)
        for aisle, items in aisles.items():
            item_names = items if isinstance(items, list) else []
            if item_names:
                lines.append(f"{aisle}: {', '.join(item_names[:8])}")

    lines.append(_footer(APP_FOOTER, lang))
    return "\n".join(lines)


def format_grocery_list(title: str, payload: Dict[str, Any], lang: str = "en") -> str:
    """Format a grocery list as shareable text."""
    header = "🛒 Lista de compras de la semana" if lang.startswith("es") else "🛒 Grocery List for This Week"
    lines = [header, ""]

    grocery = payload.get("grocery", payload)
    aisles = grocery.get("aisles", {}) if isinstance(grocery, dict) else {}

    # Aisle emoji mapping
    aisle_emojis = {
        "produce": "🥬", "meat": "🥩", "dairy": "🧀", "bakery": "🍞",
        "frozen": "🧊", "pantry": "🫙", "beverages": "🥤", "snacks": "🍿",
    }

    if aisles:
        for aisle, items in aisles.items():
            emoji = aisle_emojis.get(aisle.lower(), "📦")
            lines.append(f"{emoji} {aisle}")
            for item in (items if isinstance(items, list) else []):
                lines.append(f"□ {item}")
            lines.append("")
    else:
        # Fallback: try items list
        items = payload.get("items", [])
        for item in items:
            name = item.get("name", item) if isinstance(item, dict) else str(item)
            lines.append(f"□ {name}")

    lines.append(_footer(APP_FOOTER_SHORT, lang))
    return "\n".join(lines)


def format_routine(title: str, payload: Dict[str, Any], lang: str = "en") -> str:
    """Format a routine artifact as shareable text."""
    lines = [f"🌙 {title}", ""]

    plan_text = payload.get("plan_text", "")
    steps = payload.get("steps", [])

    if steps:
        for step in steps:
            time_str = step.get("time", "")
            desc = step.get("description", step.get("name", ""))
            duration = step.get("duration", "")
            if time_str and desc:
                line = f"{time_str} — {desc}"
                if duration:
                    line += f" ({duration})"
                lines.append(line)
            elif desc:
                lines.append(f"• {desc}")
    elif plan_text:
        text = plan_text.strip()
        if len(text) > 800:
            text = text[:800] + "..."
        lines.append(text)

    lines.append(_footer(APP_FOOTER_ROUTINE, lang))
    return "\n".join(lines)


def format_artifact_for_share(
    artifact_type: str,
    title: str,
    payload: Dict[str, Any],
    lang: str = "en",
) -> str:
    """Format any artifact type for sharing.

    Args:
        lang: Language code (e.g., "en", "es") for footer localization.
    """
    if artifact_type == "meal_plan":
        return format_meal_plan(title, payload, lang=lang)
    elif artifact_type == "bedtime_routine":
        return format_routine(title, payload, lang=lang)
    elif artifact_type == "chore_schedule":
        return format_routine(title, payload, lang=lang)  # Similar format
    else:
        # Generic fallback
        text = payload.get("plan_text", payload.get("text", ""))
        if not text:
            text = title
        return f"{title}\n\n{text}\n{_footer(APP_FOOTER_SHORT, lang)}"

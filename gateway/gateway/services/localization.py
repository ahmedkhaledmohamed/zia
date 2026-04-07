"""Localization helpers for multi-language AI responses.

M3.5: Provides language instruction strings that agents inject into
their synthesis prompts so the LLM responds in the user's language.

M9.2: Adds per-agent Spanish instructions for culturally adapted responses.
"""
from typing import Dict, Any

# Languages we actively support with tailored instructions
SUPPORTED_LANGUAGES = {
    "en": "English",
    "es": "Spanish (Latin American)",
}

# Default language
DEFAULT_LANGUAGE = "en"

# ---------------------------------------------------------------------------
# M9.2  Per-agent Spanish instructions
# ---------------------------------------------------------------------------
AGENT_INSTRUCTIONS_ES: Dict[str, str] = {
    "meal_planning": (
        "Responde en español natural. Usa nombres de recetas en español. "
        "Adapta las sugerencias a cocinas latinoamericanas y españolas "
        "cuando sea apropiado."
    ),
    "routines": (
        "Responde en español. Usa términos familiares para rutinas "
        "infantiles. Usa 'acostarse' no 'ir a la cama'."
    ),
    "chores": (
        "Responde en español. Adapta las tareas domésticas al contexto "
        "cultural hispano."
    ),
    "activities": (
        "Responde en español. Sugiere actividades culturalmente apropiadas."
    ),
    "school": (
        "Responde en español. Adapta al sistema escolar local."
    ),
    "health": (
        "Responde en español. Incluye siempre un aviso médico: "
        "'Consulta a tu pediatra.'"
    ),
    "events": (
        "Responde en español. Considera celebraciones culturales hispanas."
    ),
    "travel": (
        "Responde en español. Adapta al contexto familiar hispano."
    ),
    "generic": (
        "Responde en español de forma natural, cálida y cercana."
    ),
    "briefing": (
        "Responde en español. Usa un tono matutino positivo y motivador."
    ),
    "weekly_review": (
        "Responde en español. Celebra los logros de la semana."
    ),
}


def get_agent_language_instruction(language: str, agent_type: str) -> str:
    """Return a per-agent language instruction string.

    For English (or missing language) returns an empty string.
    For Spanish returns the tailored instruction for the given agent type,
    falling back to the generic Spanish instruction for unknown agents.

    Args:
        language: ISO-639-1 code (e.g. "en", "es").
        agent_type: Agent key such as "meal_planning", "routines", etc.

    Returns:
        Instruction string (may be empty for English).
    """
    if not language or language == "en":
        return ""

    if language == "es":
        return AGENT_INSTRUCTIONS_ES.get(
            agent_type,
            AGENT_INSTRUCTIONS_ES["generic"],
        )

    # Unsupported language — return a generic directive
    lang_name = SUPPORTED_LANGUAGES.get(language, language)
    return f"Responde completamente en {lang_name}."


def get_language_instruction(context: Dict[str, Any]) -> str:
    """Build a language instruction string for agent synthesis prompts.

    Returns an empty string for English (default), or a clear instruction
    for non-English languages so the LLM responds in that language.

    Args:
        context: Agent context dict (contains "language" key from build_context)

    Returns:
        Language instruction to append to the synthesis system prompt,
        or empty string for English.
    """
    lang = context.get("language", DEFAULT_LANGUAGE)

    if not lang or lang == "en":
        return ""

    if lang == "es":
        return (
            "\n\nIMPORTANT — LANGUAGE: Respond entirely in Spanish (Latin American). "
            "Use friendly, informal tone (tú). "
            "Translate all recipe names, ingredient names, instructions, "
            "routine steps, and chore descriptions to Spanish. "
            "Keep proper nouns and brand names in their original form."
        )

    # For unsupported languages, give a generic instruction
    return (
        f"\n\nIMPORTANT — LANGUAGE: Respond in {lang}. "
        "Translate all content including recipe names, instructions, "
        "and descriptions. Keep proper nouns in their original form."
    )


def get_language_name(context: Dict[str, Any]) -> str:
    """Get the human-readable language name for the current context."""
    lang = context.get("language", DEFAULT_LANGUAGE)
    return SUPPORTED_LANGUAGES.get(lang, lang)

"""Localization helpers for multi-language AI responses.

M3.5: Provides language instruction strings that agents inject into
their synthesis prompts so the LLM responds in the user's language.
"""
from typing import Dict, Any

# Languages we actively support with tailored instructions
SUPPORTED_LANGUAGES = {
    "en": "English",
    "es": "Spanish (Latin American)",
}

# Default language
DEFAULT_LANGUAGE = "en"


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

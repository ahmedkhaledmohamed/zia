"""
Shared text cleaning utilities for source loaders.
"""

import re


def clean_text(t: str) -> str:
    """
    Clean and normalize text from various sources.

    - Removes null bytes
    - Normalizes excessive whitespace
    - Collapses multiple newlines

    Args:
        t: Raw text

    Returns:
        Cleaned text
    """
    # Remove null bytes
    t = t.replace("\x00", " ")

    # Normalize whitespace before newlines
    t = re.sub(r"\s+\n", "\n", t)

    # Collapse multiple newlines to double newline
    t = re.sub(r"\n{2,}", "\n\n", t)

    return t.strip()

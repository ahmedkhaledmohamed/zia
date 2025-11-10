"""
RAG chunking and text processing utilities.
"""

import re
import os
from typing import List


def normalize_ws(text: str) -> str:
    """Normalize whitespace in text."""
    return re.sub(r"\s+", " ", (text or "")).strip()


def chunks(text: str, size: int, overlap: int) -> list[str]:
    """
    Split text into overlapping chunks based on word count.

    Args:
        text: Text to chunk
        size: Target chunk size in words
        overlap: Number of words to overlap between chunks

    Returns:
        List of text chunks
    """
    text = text.strip()
    if not text:
        return []

    tokens = text.split()
    out, i = [], 0

    while i < len(tokens):
        j = min(len(tokens), i + size)
        out.append(" ".join(tokens[i:j]))
        i = j - overlap if j - overlap > i else j

    return out


def min_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def doc_id_for_path(path: str) -> str:
    """
    Generate a stable document ID for a file path.

    Includes file size to detect changes without reading content.

    Args:
        path: File path

    Returns:
        Stable document identifier
    """
    try:
        sz = os.path.getsize(path)
    except Exception:
        sz = 0

    return f"{os.path.abspath(path)}::{sz}"

"""
Markdown file loader.
"""

from pathlib import Path
from .shared import clean_text


def load_md(path: str) -> str:
    """
    Load and clean markdown file.

    Args:
        path: Path to markdown file

    Returns:
        Cleaned text content
    """
    p = Path(path)
    return clean_text(p.read_text(encoding="utf-8"))

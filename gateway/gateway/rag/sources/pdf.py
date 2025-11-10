"""
PDF file loader.
"""

from pypdf import PdfReader
from .shared import clean_text


def load_pdf(path: str) -> str:
    """
    Load and clean PDF file.

    Args:
        path: Path to PDF file

    Returns:
        Cleaned text content from all pages
    """
    reader = PdfReader(path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return clean_text("\n".join(pages))

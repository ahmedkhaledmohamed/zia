"""
Provider-agnostic embedding client.

Supports:
- OpenAI (text-embedding-3-large, text-embedding-3-small, etc.)
- HuggingFace Inference API (for OSS embeddings)
"""

import os
import requests
from typing import List


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for a list of texts using the configured provider.

    Args:
        texts: List of text strings to embed

    Returns:
        List of embedding vectors (each is a list of floats)

    Raises:
        RuntimeError: If provider is unknown or API call fails
    """
    provider = os.getenv("EMBEDDING_PROVIDER", "openai").lower()
    model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")

    if provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        resp = client.embeddings.create(model=model, input=texts)
        return [d.embedding for d in resp.data]

    if provider == "hf_api":
        token = os.getenv("HF_API_TOKEN")
        headers = {"Authorization": f"Bearer {token}"} if token else {}

        # HuggingFace Inference API (2026+) — router.huggingface.co
        urls = [
            f"https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction",
            f"https://api-inference.huggingface.co/pipeline/feature-extraction/{model}",
            f"https://api-inference.huggingface.co/models/{model}",
        ]

        resp = None
        for url in urls:
            resp = requests.post(url, headers=headers, json={"inputs": texts}, timeout=120)
            if resp.status_code not in (404, 410):
                break

        resp.raise_for_status()
        data = resp.json()

        # Handle raw list-of-lists format (feature-extraction returns [[float,...]])
        if isinstance(data, list) and len(data) > 0:
            if isinstance(data[0], list) and isinstance(data[0][0], (int, float)):
                return data
            if isinstance(data[0], (int, float)):
                return [data]  # Single text input returns flat list
            if isinstance(data[0], dict) and "embedding" in data[0]:
                return [row["embedding"] for row in data]

        # Normalize dict format
        if isinstance(data, dict) and "data" in data:
            return [row["embedding"] for row in data["data"]]

        raise RuntimeError(f"Unexpected HF embeddings response: {str(data)[:200]}")

    raise RuntimeError(f"Unknown EMBEDDING_PROVIDER: {provider}")

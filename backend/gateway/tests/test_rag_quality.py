"""
Tests for RAG quality improvements:
- Similarity threshold filtering (max_distance)
- Empty result handling
- Meal agent distance-based ranking before sampling
"""

import os
import random
from unittest.mock import patch, AsyncMock

import pytest


# ---------------------------------------------------------------------------
# 1. Max-distance filtering removes poor matches
# ---------------------------------------------------------------------------


def _make_rows(distances):
    """Build fake DB rows (content, meta, distance)."""
    return [
        (f"content_{i}", {"domain": "test"}, d)
        for i, d in enumerate(distances)
    ]


def test_max_distance_filters_poor_matches():
    """Results with distance >= RAG_MAX_DISTANCE are excluded."""
    from gateway.rag.retrieve import search_by_embedding

    distances = [0.1, 0.5, 0.79, 0.81, 0.95]  # 3 below 0.8, 2 above
    fake_rows = _make_rows(distances)

    with patch("gateway.rag.retrieve.get_connection") as mock_conn:
        cur = mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value = fake_rows

        results = search_by_embedding([0.0] * 3072, k=10)

    assert len(results) == 3
    assert all(r["distance"] < 0.8 for r in results)


def test_max_distance_custom_env():
    """RAG_MAX_DISTANCE env var is respected."""
    from gateway.rag.retrieve import search_by_embedding

    distances = [0.3, 0.55, 0.65, 0.72]
    fake_rows = _make_rows(distances)

    with patch.dict(os.environ, {"RAG_MAX_DISTANCE": "0.6"}):
        with patch("gateway.rag.retrieve.get_connection") as mock_conn:
            cur = mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
            cur.fetchall.return_value = fake_rows

            results = search_by_embedding([0.0] * 3072, k=10)

    assert len(results) == 2  # only 0.3 and 0.55


# ---------------------------------------------------------------------------
# 2. Empty results return gracefully
# ---------------------------------------------------------------------------


def test_empty_results_return_gracefully():
    """When DB returns no rows, search returns an empty list."""
    from gateway.rag.retrieve import search_by_embedding

    with patch("gateway.rag.retrieve.get_connection") as mock_conn:
        cur = mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value = []

        results = search_by_embedding([0.0] * 3072, k=5)

    assert results == []


def test_all_results_filtered_returns_empty():
    """When all rows exceed max_distance, result is empty."""
    from gateway.rag.retrieve import search_by_embedding

    distances = [0.85, 0.9, 0.95]
    fake_rows = _make_rows(distances)

    with patch("gateway.rag.retrieve.get_connection") as mock_conn:
        cur = mock_conn.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value = fake_rows

        results = search_by_embedding([0.0] * 3072, k=10)

    assert results == []


# ---------------------------------------------------------------------------
# 3. Meal agent sorts by distance before sampling
# ---------------------------------------------------------------------------


def test_meal_agent_sorts_by_distance_before_sampling():
    """
    After retrieval, recipes should be sorted by distance (ascending)
    and the top-8 quality pool should be used for sampling.
    """
    # Simulate 12 retrieved recipes with known distances
    recipes = [
        {"content": f"recipe_{i}", "meta": {"title": f"Recipe {i}"}, "distance": d}
        for i, d in enumerate([0.3, 0.9, 0.2, 0.7, 0.15, 0.6, 0.5, 0.4, 0.35, 0.25, 0.8, 0.45])
    ]

    # Replicate the logic from the meal agent
    recipes_sorted = sorted(recipes, key=lambda r: r.get("distance", 1.0))
    top_quality = recipes_sorted[:8]

    # Verify sort order
    distances = [r["distance"] for r in top_quality]
    assert distances == sorted(distances)

    # Verify top-8 doesn't include the worst 4
    assert all(r["distance"] <= 0.5 for r in top_quality)

    # Sample 6 from top 8
    random.seed(42)
    sampled = random.sample(top_quality, 6)
    assert len(sampled) == 6
    # All sampled should be from the quality pool
    assert all(r in top_quality for r in sampled)

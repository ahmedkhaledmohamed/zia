"""
Experiments configuration and loading.

Experiments are defined via EXPERIMENTS_JSON environment variable as a JSON array.
"""

import os
import json
from pydantic import BaseModel
from typing import List, Dict


class Variant(BaseModel):
    """A single variant in an experiment."""
    key: str
    weight: float  # 0..1


class Experiment(BaseModel):
    """An A/B experiment definition."""
    key: str
    scope: str  # "planning" | "synthesis" | "prompt"
    description: str = ""
    variants: List[Variant]


def load_experiments() -> Dict[str, Experiment]:
    """
    Load experiments from EXPERIMENTS_JSON environment variable.

    Returns a dict keyed by experiment.key for fast lookup.
    If EXPERIMENTS_JSON is not set, returns an empty dict (no active experiments).
    """
    raw = os.getenv("EXPERIMENTS_JSON", "").strip()
    if not raw:
        # No active experiments
        return {}

    try:
        obj = json.loads(raw)
        return {e["key"]: Experiment(**e) for e in obj}
    except Exception as e:
        # Log error but don't crash - fail gracefully
        print(f"⚠️  Failed to load experiments: {e}")
        return {}

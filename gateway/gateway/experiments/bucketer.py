"""
Deterministic user bucketing for A/B experiments.

Uses consistent hashing to assign users to variants based on user_id + experiment key.
"""

import hashlib
from .config import Experiment


def bucket(user_id: int, exp: Experiment) -> str:
    """
    Deterministically bucket a user into a variant for the given experiment.

    Algorithm:
    1. Hash(user_id + experiment.key) → hex string
    2. Convert first 8 hex chars to int → normalize to [0, 1)
    3. Walk cumulative weights to pick variant

    Args:
        user_id: The user's ID
        exp: The experiment definition

    Returns:
        The variant key (e.g., "A" or "B")
    """
    # Deterministic hash: user_id + experiment key
    h = hashlib.sha256(f"{user_id}:{exp.key}".encode()).hexdigest()

    # Convert first 8 hex chars to float in [0, 1)
    x = int(h[:8], 16) / 0xFFFFFFFF

    # Walk cumulative weights
    cumulative = 0.0
    for v in exp.variants:
        cumulative += v.weight
        if x <= cumulative + 1e-9:  # Small epsilon for floating point comparison
            return v.key

    # Fallback to last variant (shouldn't happen if weights sum to 1.0)
    return exp.variants[-1].key

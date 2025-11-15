"""
Model routing and caching for cost and latency optimization (Step 19).

This module provides:
- Intelligent model selection (cheap vs expensive based on prompt complexity)
- Redis-backed caching for planner and synthesis outputs
- Cache key generation based on intent, prompt, and profile
"""
import os
import hashlib
import json
from typing import Dict, Any, Literal, Optional

import redis

from gateway.agents.llm_runtime import run_planner, run_synthesis

Step = Literal["planner", "synthesis"]


def _redis() -> Optional["redis.Redis"]:
    """Get Redis connection if available."""
    url = os.getenv("REDIS_URL")
    if not url:
        return None
    try:
        return redis.from_url(url, decode_responses=True)
    except Exception:
        return None


def _should_cache(prompt: str) -> bool:
    """Determine if this prompt should be cached based on length."""
    if os.getenv("CACHE_ENABLE", "false").lower() != "true":
        return False
    max_chars = int(os.getenv("CACHE_MAX_PROMPT_CHARS", "1200"))
    return len(prompt) <= max_chars


def _cache_key(step: Step, intent: str, prompt: str, profile_snippet: str) -> str:
    """Generate cache key from step, intent, prompt, and profile."""
    h = hashlib.sha256()
    h.update(prompt.encode("utf-8"))
    h.update(b"||")
    h.update(profile_snippet.encode("utf-8"))
    return f"cache:{step}:{intent}:{h.hexdigest()}"


def _cache_get(step: Step, intent: str, prompt: str, profile_snippet: str) -> Optional[Dict[str, Any]]:
    """Retrieve cached result if available."""
    if not _should_cache(prompt):
        return None
    r = _redis()
    if not r:
        return None
    key = _cache_key(step, intent, prompt, profile_snippet)
    raw = r.get(key)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def _cache_set(step: Step, intent: str, prompt: str, profile_snippet: str, value: Dict[str, Any]) -> None:
    """Store result in cache with TTL."""
    if not _should_cache(prompt):
        return
    r = _redis()
    if not r:
        return
    key = _cache_key(step, intent, prompt, profile_snippet)
    ttl = int(os.getenv("CACHE_TTL_S", "300"))
    try:
        r.setex(key, ttl, json.dumps(value))
    except Exception:
        pass


def choose_model(step: Step, intent: str, prompt: str) -> str:
    """
    Choose model based on prompt complexity.

    Simple heuristic: short prompts use cheap model; longer use expensive.
    You can extend this later (e.g., specific intents always expensive).

    Args:
        step: "planner" or "synthesis"
        intent: User intent (meal_planning, routines, generic)
        prompt: The prompt text

    Returns:
        Model identifier (e.g., "openai/gpt-4o-mini")
    """
    cheap = os.getenv("ROUTING_CHEAP_MODEL", os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini"))
    expensive = os.getenv("ROUTING_EXPENSIVE_MODEL", os.getenv("MODEL_PLANNING", "openai/gpt-4o-mini"))

    txt = prompt.strip()
    n = len(txt)

    if step == "planner":
        thr = int(os.getenv("ROUTING_PLANNER_CHEAP_THRESHOLD_CHARS", "220"))
    else:
        thr = int(os.getenv("ROUTING_SYNTH_CHEAP_THRESHOLD_CHARS", "160"))

    # Simple rule: short → cheap, long → expensive.
    # You can special-case intents later, e.g. always expensive for routines.
    if n <= thr:
        return cheap
    return expensive


def run_planner_routed(
    intent: str,
    user_prompt: str,
    system: str,
    profile_snippet: str,
    max_tokens: int = 600
) -> Dict[str, Any]:
    """
    Run planner with model routing and caching.

    Args:
        intent: User intent (meal_planning, routines, generic)
        user_prompt: User message
        system: System prompt
        profile_snippet: Profile JSON string for cache key
        max_tokens: Max output tokens

    Returns:
        {
            "text": str,
            "usage": {...},
            "cost_usd": float,
            "meta": {
                "routed_model": str,
                "cache_hit": bool,
                "cache_step": str
            }
        }
    """
    # 1. cache lookup
    cached = _cache_get("planner", intent, user_prompt, profile_snippet)
    if cached:
        # Honor cached text + usage; cost is zero for this request.
        cached["cost_usd"] = 0.0
        cached.setdefault("meta", {})
        cached["meta"]["cache_hit"] = True
        cached["meta"]["cache_step"] = "planner"
        return cached

    # 2. model routing
    model = choose_model("planner", intent, user_prompt)

    # 3. run LLM
    res = run_planner(model, system, user_prompt, max_tokens=max_tokens)
    res.setdefault("meta", {})
    res["meta"].update({
        "routed_model": model,
        "cache_hit": False,
        "cache_step": "planner",
    })

    # 4. store in cache
    _cache_set("planner", intent, user_prompt, profile_snippet, res)

    return res


def run_synthesis_routed(
    intent: str,
    user_prompt: str,
    system: str,
    profile_snippet: str,
    max_tokens: int = 800
) -> Dict[str, Any]:
    """
    Run synthesis with model routing and caching.

    Args:
        intent: User intent (meal_planning, routines, generic)
        user_prompt: User message
        system: System prompt
        profile_snippet: Profile JSON string for cache key
        max_tokens: Max output tokens

    Returns:
        {
            "text": str,
            "usage": {...},
            "cost_usd": float,
            "meta": {
                "routed_model": str,
                "cache_hit": bool,
                "cache_step": str
            }
        }
    """
    cached = _cache_get("synthesis", intent, user_prompt, profile_snippet)
    if cached:
        cached["cost_usd"] = 0.0
        cached.setdefault("meta", {})
        cached["meta"]["cache_hit"] = True
        cached["meta"]["cache_step"] = "synthesis"
        return cached

    model = choose_model("synthesis", intent, user_prompt)
    res = run_synthesis(model, system, user_prompt, max_tokens=max_tokens)
    res.setdefault("meta", {})
    res["meta"].update({
        "routed_model": model,
        "cache_hit": False,
        "cache_step": "synthesis",
    })

    _cache_set("synthesis", intent, user_prompt, profile_snippet, res)

    return res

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


def _cache_key(step: Step, intent: str, prompt: str) -> str:
    """Generate cache key from step, intent, and prompt (shared across users)."""
    h = hashlib.sha256()
    h.update(prompt.encode("utf-8"))
    return f"cache:{step}:{intent}:{h.hexdigest()}"


def _cache_get(step: Step, intent: str, prompt: str, user_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve cached result if available and from a different user.

    Args:
        step: Planning or synthesis step
        intent: User intent (meal_planning, routines, etc.)
        prompt: User prompt text
        user_id: Current user ID

    Returns:
        Cached result if found and created by a different user, None otherwise
    """
    if not _should_cache(prompt):
        return None
    r = _redis()
    if not r:
        return None
    key = _cache_key(step, intent, prompt)
    raw = r.get(key)
    if not raw:
        return None
    try:
        cached = json.loads(raw)
        # Skip cache if same user generated it (force fresh results)
        if cached.get("_cache_user_id") == user_id:
            return None
        return cached
    except Exception:
        return None


def _cache_set(step: Step, intent: str, prompt: str, user_id: int, value: Dict[str, Any]) -> None:
    """Store result in cache with TTL and user ID.

    Args:
        step: Planning or synthesis step
        intent: User intent
        prompt: User prompt text
        user_id: Current user ID (to track who created this cache entry)
        value: Result to cache
    """
    if not _should_cache(prompt):
        return
    r = _redis()
    if not r:
        return
    key = _cache_key(step, intent, prompt)
    ttl = int(os.getenv("CACHE_TTL_S", "300"))
    try:
        # Store user_id with cached value to prevent same-user cache hits
        value_with_user = {**value, "_cache_user_id": user_id}
        r.setex(key, ttl, json.dumps(value_with_user))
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
    cheap = os.getenv("ROUTING_CHEAP_MODEL", os.getenv("MODEL_SYNTHESIS", "groq/llama-3.3-70b-versatile"))
    expensive = os.getenv("ROUTING_EXPENSIVE_MODEL", os.getenv("MODEL_PLANNING", "groq/llama-3.3-70b-versatile"))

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
    user_id: int,
    max_tokens: int = 600
) -> Dict[str, Any]:
    """
    Run planner with model routing and cross-user caching.

    Args:
        intent: User intent (meal_planning, routines, generic)
        user_prompt: User message
        system: System prompt
        user_id: Current user ID (cache shared across users, but not for same user)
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
    # 1. cache lookup (skip if same user generated the cache)
    cached = _cache_get("planner", intent, user_prompt, user_id)
    if cached:
        # Remove internal cache metadata before returning
        cached.pop("_cache_user_id", None)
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

    # 4. store in cache with user_id
    _cache_set("planner", intent, user_prompt, user_id, res)

    return res


def run_synthesis_routed(
    intent: str,
    user_prompt: str,
    system: str,
    user_id: int,
    max_tokens: int = 800
) -> Dict[str, Any]:
    """
    Run synthesis with model routing and cross-user caching.

    Args:
        intent: User intent (meal_planning, routines, generic)
        user_prompt: User message
        system: System prompt
        user_id: Current user ID (cache shared across users, but not for same user)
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
    cached = _cache_get("synthesis", intent, user_prompt, user_id)
    if cached:
        # Remove internal cache metadata before returning
        cached.pop("_cache_user_id", None)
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

    _cache_set("synthesis", intent, user_prompt, user_id, res)

    return res


from typing import AsyncGenerator, Callable, Awaitable

async def stream_synthesis_routed(
    intent: str,
    user_prompt: str,
    system: str,
    user_id: int,
    max_tokens: int = 800,
    on_token: Optional[Callable[[str], Awaitable[None]]] = None,
) -> Dict[str, Any]:
    """
    Stream synthesis with model routing. Yields tokens via callback.

    Args:
        intent: User intent (meal_planning, routines, generic)
        user_prompt: User message
        system: System prompt
        user_id: Current user ID
        max_tokens: Max output tokens
        on_token: Optional async callback for each token

    Returns:
        Same format as run_synthesis_routed
    """
    from gateway.agents.llm_runtime import stream_llm_chat

    # Check cache first
    cached = _cache_get("synthesis", intent, user_prompt, user_id)
    if cached:
        cached.pop("_cache_user_id", None)
        cached["cost_usd"] = 0.0
        cached.setdefault("meta", {})
        cached["meta"]["cache_hit"] = True
        cached["meta"]["cache_step"] = "synthesis"
        # Stream cached text token by token for consistent UX
        if on_token and cached.get("text"):
            # Split into chunks to simulate streaming
            text = cached["text"]
            chunk_size = 10  # characters per chunk
            for i in range(0, len(text), chunk_size):
                await on_token(text[i:i+chunk_size])
        return cached

    model = choose_model("synthesis", intent, user_prompt)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_prompt},
    ]

    full_text = ""
    usage_data = None

    async for token, usage in stream_llm_chat(model, messages, max_tokens=max_tokens, temperature=0.7):
        if token:
            full_text += token
            if on_token:
                await on_token(token)
        if usage:
            usage_data = usage

    # Build result
    res = {
        "text": full_text,
        "usage": usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
        "cost_usd": usage_data.get("cost_usd", 0.0) if usage_data else 0.0,
        "meta": {
            "routed_model": model,
            "cache_hit": False,
            "cache_step": "synthesis",
        }
    }

    # Cache the result
    _cache_set("synthesis", intent, user_prompt, user_id, res)

    return res

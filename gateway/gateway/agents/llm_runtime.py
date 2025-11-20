"""
Unified LLM runtime for agents.

Provides consistent interfaces for calling OpenAI and Anthropic models,
as well as helpers for embedding and RAG retrieval.
"""
import os
import json
from typing import Dict, List, Any, Optional
import httpx

from gateway.model_router import ModelRouter
from gateway.rag.retrieve import search_recipes, search_knowledge, search_all


def call_llm_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.3,
    frequency_penalty: float = 0.0,
    presence_penalty: float = 0.0,
) -> Dict[str, Any]:
    """
    Call an LLM (OpenAI or Anthropic) with a list of messages.

    Args:
        model: Model identifier (e.g., "openai/gpt-4o-mini")
        messages: List of conversation messages
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0-2.0, higher = more random)
        frequency_penalty: Penalize frequent tokens (OpenAI only, -2.0 to 2.0)
        presence_penalty: Penalize repeated topics (OpenAI only, -2.0 to 2.0)

    Returns:
        {
            "text": str,
            "usage": {"input_tokens": int, "output_tokens": int, "total_tokens": int},
            "cost_usd": float
        }
    """
    if model.startswith("openai/"):
        return _call_openai_chat(
            model.replace("openai/", ""),
            messages,
            max_tokens,
            temperature,
            frequency_penalty,
            presence_penalty,
        )
    elif model.startswith("anthropic/"):
        return _call_anthropic_chat(model.replace("anthropic/", ""), messages, max_tokens, temperature)
    else:
        raise ValueError(f"Unknown model provider: {model}")


def _call_openai_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    temperature: float,
    frequency_penalty: float = 0.0,
    presence_penalty: float = 0.0,
) -> Dict[str, Any]:
    """Call OpenAI Chat Completion API."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "frequency_penalty": frequency_penalty,
        "presence_penalty": presence_penalty,
    }

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get("total_tokens", input_tokens + output_tokens)

    # Rough cost estimation for gpt-4o-mini
    # $0.15 per 1M input tokens, $0.60 per 1M output tokens
    cost_usd = (input_tokens * 0.15 / 1_000_000) + (output_tokens * 0.60 / 1_000_000)

    return {
        "text": text,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
        },
        "cost_usd": cost_usd,
    }


def _call_anthropic_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    temperature: float,
) -> Dict[str, Any]:
    """Call Anthropic Messages API."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set")

    # Separate system message from user/assistant messages
    system_msg = ""
    chat_messages = []

    for msg in messages:
        if msg["role"] == "system":
            system_msg = msg["content"]
        else:
            chat_messages.append(msg)

    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": chat_messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    if system_msg:
        payload["system"] = system_msg

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    text = data["content"][0]["text"]
    usage = data.get("usage", {})
    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)
    total_tokens = input_tokens + output_tokens

    # Rough cost estimation for claude-3-5-sonnet
    # $3 per 1M input tokens, $15 per 1M output tokens
    cost_usd = (input_tokens * 3.0 / 1_000_000) + (output_tokens * 15.0 / 1_000_000)

    return {
        "text": text,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
        },
        "cost_usd": cost_usd,
    }


def run_planner(
    model: str,
    system: str,
    user: str,
    max_tokens: int = 600,
) -> Dict[str, Any]:
    """
    Run a planning call with low temperature for structured output.

    Returns same format as call_llm_chat.
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    return call_llm_chat(model, messages, max_tokens=max_tokens, temperature=0.1)


def run_synthesis(
    model: str,
    system: str,
    user: str,
    max_tokens: int = 800,
    temperature: float = 0.7,
    frequency_penalty: float = 0.5,
    presence_penalty: float = 0.3,
) -> Dict[str, Any]:
    """
    Run a synthesis call with higher temperature for creative, varied output.

    Args:
        temperature: Default 0.7 for variety (vs 0.3 previously)
        frequency_penalty: Default 0.5 to discourage repeating same words
        presence_penalty: Default 0.3 to encourage new topics

    Returns same format as call_llm_chat.
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    return call_llm_chat(
        model,
        messages,
        max_tokens=max_tokens,
        temperature=temperature,
        frequency_penalty=frequency_penalty,
        presence_penalty=presence_penalty,
    )


async def embed_and_retrieve(
    query: str,
    k: int = 6,
    domain: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Embed a query and retrieve similar documents from RAG.

    Args:
        query: Search query
        k: Number of results
        domain: Optional domain filter ('meal_planning', 'routines', etc.)

    Returns:
        List of documents with 'meta', 'distance'
    """
    # Create router and generate embedding
    router = ModelRouter()
    query_vec = (await router.embed([query]))[0]

    # Search based on domain
    if domain == "meal_planning":
        # Use recipe search
        results = search_recipes(query_vec, k=k)
    elif domain:
        # Use knowledge search with domain filtering
        results = search_knowledge(query_vec, k=k, kind=domain)
    else:
        # Search all content
        results = search_all(query_vec, k=k)

    return results

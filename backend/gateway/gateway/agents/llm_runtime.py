"""
Unified LLM runtime for agents.

Provides consistent interfaces for calling OpenAI and Anthropic models,
as well as helpers for embedding and RAG retrieval.
"""
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

import httpx

from gateway.model_router import ModelRouter
from gateway.rag.retrieve import search_all, search_knowledge, search_recipes


class ProviderRequestError(RuntimeError):
    """A provider failure with a client-safe message."""


def _raise_provider_error(response: httpx.Response, model: str, provider: str):
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError:
        # Classify the response in memory; providers may echo private input.
        detail = response.text.lower()
        reason = "request_rejected"
        for category, fragments in (
            ("model_unavailable", ("model_not_available", "model_not_found", "deprecated", "does not exist")),
            ("context_length_exceeded", ("context_length", "context length", "maximum context")),
            ("unsupported_parameter", ("unsupported parameter", "unknown parameter", "invalid parameter")),
            ("insufficient_credit", ("insufficient", "credit balance", "payment required")),
        ):
            if any(fragment in detail for fragment in fragments):
                reason = category
                break
        diagnostic = {
            "event": "llm_request_rejected", "provider": provider,
            "model": model if re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", model) else "invalid_identifier",
            "status_code": response.status_code, "reason": reason,
        }
        logging.getLogger(__name__).error(json.dumps(diagnostic))
        raise ProviderRequestError("Generation is temporarily unavailable. Please try again later.") from None


def call_llm_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.3,
    frequency_penalty: float = 0.0,
    presence_penalty: float = 0.0,
    response_schema: dict | None = None,
    schema_name: str = "meal_selection",
    timeout_seconds: float = 30.0,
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
        response_schema: Optional JSON schema for Together structured output.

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
    elif model.startswith("groq/"):
        return _call_groq_chat(model.replace("groq/", ""), messages, max_tokens, temperature)
    elif model.startswith("together/"):
        return _call_openai_chat(
            model.replace("together/", ""),
            messages,
            max_tokens,
            temperature,
            frequency_penalty,
            presence_penalty,
            base_url="https://api.together.xyz/v1",
            api_key_env="TOGETHER_API_KEY",
            response_schema=response_schema,
            schema_name=schema_name,
            timeout_seconds=timeout_seconds,
        )
    else:
        raise ValueError(f"Unknown model provider: {model}")


def _call_openai_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    temperature: float,
    frequency_penalty: float = 0.0,
    presence_penalty: float = 0.0,
    base_url: str = "https://api.openai.com/v1",
    api_key_env: str = "OPENAI_API_KEY",
    response_schema: dict | None = None,
    schema_name: str = "meal_selection",
    timeout_seconds: float = 30.0,
) -> Dict[str, Any]:
    """Call OpenAI-compatible Chat Completion API (works with Together, Groq, etc.)."""
    api_key = os.getenv(api_key_env)
    if not api_key:
        raise ValueError(f"{api_key_env} not set")

    url = f"{base_url}/chat/completions"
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
    if response_schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "schema": response_schema},
        }
        if api_key_env == "TOGETHER_API_KEY":
            from gateway.model_router.task_policy import TEXT_MODELS
            specification = TEXT_MODELS.get("together/" + model)
            if specification is not None:
                if specification.reasoning is not None:
                    payload["reasoning"] = {"enabled": specification.reasoning}
                if specification.reasoning_effort is not None:
                    payload["reasoning_effort"] = specification.reasoning_effort

    with httpx.Client(timeout=timeout_seconds) as client:
        resp = client.post(url, headers=headers, json=payload)
        _raise_provider_error(resp, model, "together" if api_key_env == "TOGETHER_API_KEY" else "openai")
        data = resp.json()

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get("total_tokens", input_tokens + output_tokens)

    # Rough cost estimation for gpt-4o-mini
    # $0.15 per 1M input tokens, $0.60 per 1M output tokens
    cost_usd = (input_tokens * 0.15 / 1_000_000) + (output_tokens * 0.60 / 1_000_000)
    if api_key_env == "TOGETHER_API_KEY":
        from gateway.model_router.task_policy import TEXT_MODELS
        specification = TEXT_MODELS.get("together/" + model)
        if specification is not None:
            cost_usd = float((input_tokens * specification.input_usd_per_million
                              + output_tokens * specification.output_usd_per_million) / 1_000_000)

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


def _call_groq_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    temperature: float,
) -> Dict[str, Any]:
    """Call Groq Chat Completion API (OpenAI-compatible)."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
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

    # Groq is free-tier / near-zero cost for OSS models
    cost_usd = 0.0

    return {
        "text": text,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
        },
        "cost_usd": cost_usd,
    }


# ============================================================================
# STREAMING VERSIONS - for true token-by-token streaming
# ============================================================================

from typing import AsyncGenerator, Tuple


async def stream_openai_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.7,
    base_url: str = "https://api.openai.com/v1",
    api_key_env: str = "OPENAI_API_KEY",
) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
    """
    Stream tokens from OpenAI-compatible Chat Completion API.

    Yields:
        Tuple of (token_text, usage_dict_or_none)
        - During streaming: (token, None)
        - At end: ("", usage_dict with input_tokens, output_tokens, cost_usd)
    """
    api_key = os.getenv(api_key_env)
    if not api_key:
        raise ValueError(f"{api_key_env} not set")

    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            usage_data = None

            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:]
                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                # Check for usage in final chunk
                if "usage" in chunk and chunk["usage"] is not None:
                    usage = chunk["usage"]
                    input_tokens = usage.get("prompt_tokens", 0)
                    output_tokens = usage.get("completion_tokens", 0)
                    cost_usd = (input_tokens * 0.15 / 1_000_000) + (output_tokens * 0.60 / 1_000_000)
                    usage_data = {
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "cost_usd": cost_usd,
                    }

                # Extract token from delta
                choices = chunk.get("choices", [])
                if choices:
                    delta = choices[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        yield (content, None)

            # Yield final usage data
            if usage_data:
                yield ("", usage_data)


async def stream_anthropic_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.7,
) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
    """
    Stream tokens from Anthropic Messages API.

    Yields:
        Tuple of (token_text, usage_dict_or_none)
        - During streaming: (token, None)
        - At end: ("", usage_dict with input_tokens, output_tokens, cost_usd)
    """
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
        "stream": True,
    }
    if system_msg:
        payload["system"] = system_msg

    input_tokens = 0
    output_tokens = 0

    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            resp.raise_for_status()

            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:]

                try:
                    event = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                event_type = event.get("type", "")

                # Track usage from message_start
                if event_type == "message_start":
                    usage = event.get("message", {}).get("usage", {})
                    input_tokens = usage.get("input_tokens", 0)

                # Stream content deltas
                elif event_type == "content_block_delta":
                    delta = event.get("delta", {})
                    text = delta.get("text", "")
                    if text:
                        yield (text, None)

                # Get final usage from message_delta
                elif event_type == "message_delta":
                    usage = event.get("usage", {})
                    output_tokens = usage.get("output_tokens", 0)

                elif event_type == "message_stop":
                    break

    # Yield final usage data
    cost_usd = (input_tokens * 3.0 / 1_000_000) + (output_tokens * 15.0 / 1_000_000)
    yield ("", {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "cost_usd": cost_usd,
    })


async def stream_groq_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.7,
) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
    """
    Stream tokens from Groq Chat Completion API (OpenAI-compatible SSE format).

    Yields:
        Tuple of (token_text, usage_dict_or_none)
        - During streaming: (token, None)
        - At end: ("", usage_dict with input_tokens, output_tokens, cost_usd)
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            usage_data = None

            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:]
                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                if "usage" in chunk and chunk["usage"] is not None:
                    usage = chunk["usage"]
                    input_tokens = usage.get("prompt_tokens", 0)
                    output_tokens = usage.get("completion_tokens", 0)
                    usage_data = {
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "cost_usd": 0.0,  # Groq OSS models are near-zero cost
                    }

                choices = chunk.get("choices", [])
                if choices:
                    delta = choices[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        yield (content, None)

            if usage_data:
                yield ("", usage_data)


async def stream_llm_chat(
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 800,
    temperature: float = 0.7,
) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
    """
    Stream tokens from LLM (auto-detect provider from model prefix).

    Yields:
        Tuple of (token_text, usage_dict_or_none)
    """
    if model.startswith("openai/"):
        async for item in stream_openai_chat(
            model.replace("openai/", ""),
            messages,
            max_tokens,
            temperature,
        ):
            yield item
    elif model.startswith("anthropic/"):
        async for item in stream_anthropic_chat(
            model.replace("anthropic/", ""),
            messages,
            max_tokens,
            temperature,
        ):
            yield item
    elif model.startswith("groq/"):
        async for item in stream_groq_chat(
            model.replace("groq/", ""),
            messages,
            max_tokens,
            temperature,
        ):
            yield item
    elif model.startswith("together/"):
        async for item in stream_openai_chat(
            model.replace("together/", ""),
            messages,
            max_tokens,
            temperature,
            base_url="https://api.together.xyz/v1",
            api_key_env="TOGETHER_API_KEY",
        ):
            yield item
    else:
        raise ValueError(f"Unknown model provider: {model}")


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

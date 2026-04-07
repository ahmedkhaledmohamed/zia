"""
Groq provider — OpenAI-compatible API for fast OSS model inference.

Uses the OpenAI SDK with a custom base URL since Groq's API is
fully OpenAI-compatible. Supports both sync generate() and streaming.
"""

import os
import asyncio
from typing import Any, Optional

from openai import AsyncOpenAI, RateLimitError


class GroqClient:
    """Client for Groq's OpenAI-compatible inference API."""

    BASE_URL = "https://api.groq.com/openai/v1"
    MAX_RETRIES = 2
    RETRY_DELAY_S = 1.0  # initial backoff; doubles on each retry

    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise ValueError(
                "GROQ_API_KEY is not set. "
                "Pass api_key or set the GROQ_API_KEY environment variable."
            )
        self.client = AsyncOpenAI(api_key=key, base_url=self.BASE_URL)

    async def generate(
        self,
        model: str,
        system: Optional[str],
        prompt: str,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        """
        Generate a chat completion via Groq.

        Retries on 429 (rate-limit) with exponential backoff.
        Interface matches OpenAIClient.generate().
        """
        msgs: list[dict[str, str]] = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})

        delay = self.RETRY_DELAY_S
        last_exc: Optional[Exception] = None

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                resp = await self.client.chat.completions.create(
                    model=model,
                    messages=msgs,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                out = resp.choices[0].message.content or ""

                usage: dict[str, Any] = {}
                if resp.usage:
                    usage = {
                        "prompt_tokens": resp.usage.prompt_tokens,
                        "completion_tokens": resp.usage.completion_tokens,
                        "total_tokens": resp.usage.total_tokens,
                    }

                return {
                    "provider": "groq",
                    "model": model,
                    "output_text": out,
                    "usage": usage,
                }
            except RateLimitError as exc:
                last_exc = exc
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(delay)
                    delay *= 2
                else:
                    raise

        # Should not reach here, but satisfy type-checker
        raise last_exc  # type: ignore[misc]

from typing import Any, Optional
from pydantic import BaseModel
from openai import AsyncOpenAI

class OpenAIClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate(self, model: str, system: Optional[str], prompt: str, max_tokens: int, temperature: float) -> dict[str, Any]:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        resp = await self.client.chat.completions.create(
            model=model, messages=msgs, max_tokens=max_tokens, temperature=temperature
        )
        out = resp.choices[0].message.content or ""

        # Extract usage information
        usage = {}
        if resp.usage:
            usage = {
                "prompt_tokens": resp.usage.prompt_tokens,
                "completion_tokens": resp.usage.completion_tokens,
                "total_tokens": resp.usage.total_tokens
            }

        return {"provider":"openai", "model":model, "output_text": out, "usage": usage}

    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=model, input=texts)
        return [d.embedding for d in resp.data]

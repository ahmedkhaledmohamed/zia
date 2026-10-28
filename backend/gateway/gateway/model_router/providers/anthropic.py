from typing import Any, Optional
from pydantic import BaseModel
from anthropic import AsyncAnthropic

class AnthropicClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncAnthropic(api_key=api_key)

    async def generate(self, model: str, system: Optional[str], prompt: str, max_tokens: int, temperature: float) -> dict[str, Any]:
        msgs = [{"role":"user","content": prompt}]
        resp = await self.client.messages.create(
            model=model,
            system=system or "",
            messages=msgs,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        out = "".join([c.text for c in resp.content if hasattr(c, "text")])

        # Extract usage information
        usage = {}
        if resp.usage:
            usage = {
                "input_tokens": resp.usage.input_tokens,
                "output_tokens": resp.usage.output_tokens,
                "total_tokens": resp.usage.input_tokens + resp.usage.output_tokens
            }

        return {"provider":"anthropic", "model":model, "output_text": out, "usage": usage}

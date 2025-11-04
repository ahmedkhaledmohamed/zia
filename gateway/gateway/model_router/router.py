from typing import Optional, Literal, Any
from pydantic import BaseModel
import os, asyncio

from .providers.openai import OpenAIClient
from .providers.anthropic import AnthropicClient
from gateway.observability.spans import aspan

ProviderName = Literal["openai","anthropic","together","hf"]

class GenerateParams(BaseModel):
    system: Optional[str] = None
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.2
    json_schema: Optional[dict] = None
    tools: Optional[list[dict]] = None
    model_hint: Optional[str] = None
    budget_cents: int = 5

FALLBACKS = {
    "planning": ["anthropic/claude-3-5-sonnet-latest", "openai/gpt-4o-mini"],
    "synthesis": ["openai/gpt-4o-mini", "anthropic/claude-3-5-sonnet-latest"],
}

TOKEN_TO_CENT = 0.00005  # coarse estimate; refine later

class ModelRouter:
    def __init__(self):
        self.openai = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        self.anthropic = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model_planning = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-latest")
        self.model_synthesis = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")
        self.token_limit = int(os.getenv("RUN_TOKEN_LIMIT_DEFAULT","2000"))

    def _parse(self, spec: str) -> tuple[str, str]:
        # "openai/gpt-4o-mini" -> ("openai","gpt-4o-mini")
        parts = spec.split("/", 1)
        if len(parts) == 1:
            return "openai", parts[0]
        return parts[0], parts[1]

    def _cost_ok(self, tokens: int, budget_cents: int) -> bool:
        return tokens * TOKEN_TO_CENT <= budget_cents

    async def _gen_once(self, provider: str, model: str, params: GenerateParams) -> dict[str, Any]:
        async with aspan("llm.generate", provider=provider, model=model):
            if provider == "anthropic":
                return await self.anthropic.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
            if provider == "openai":
                return await self.openai.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
            return {"provider":"stub","model":"stub-0","output_text":"(stubbed provider)"}

    async def generate(self, params: GenerateParams, phase: Literal["planning","synthesis"]="planning",
                       allowed_models: Optional[list[str]] = None) -> dict[str, Any]:
        # pick primary then fallbacks, respecting allowed_models
        chain = [params.model_hint or (self.model_planning if phase=="planning" else self.model_synthesis)] + FALLBACKS[phase]
        seen = []
        for spec in chain:
            if spec in seen: continue
            seen.append(spec)
            if allowed_models and spec not in allowed_models: continue
            provider, model = self._parse(spec)
            try:
                # naive token estimate: len(prompt)/4 + max_tokens
                approx_tokens = len(params.prompt) // 4 + params.max_tokens
                if not self._cost_ok(approx_tokens, params.budget_cents):
                    continue
                return await self._gen_once(provider, model, params)
            except Exception as e:
                # try next
                continue
        # last resort
        return {"provider":"stub","model":"stub-0","output_text":"(fell back to stub after failures or budget cap)"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")
        async with aspan("llm.embed", model=model):
            provider, m = self._parse(model)
            if provider == "openai":
                return await self.openai.embed(m, texts)
            raise NotImplementedError("Embedding only wired for OpenAI.")

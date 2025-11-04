from typing import Optional, Literal, Any
from pydantic import BaseModel
import os

from .providers.openai import OpenAIClient
from .providers.anthropic import AnthropicClient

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

class ModelRouter:
    def __init__(self):
        self.openai = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        self.anthropic = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model_planning = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-20241022")
        self.model_synthesis = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")

    def _parse(self, spec: str) -> tuple[str, str]:
        # "openai/gpt-4o-mini" -> ("openai","gpt-4o-mini")
        parts = spec.split("/", 1)
        if len(parts) == 1:
            return "openai", parts[0]
        return parts[0], parts[1]

    async def generate(self, params: GenerateParams, phase: Literal["planning","synthesis"]="planning") -> dict[str, Any]:
        model_spec = params.model_hint or (self.model_planning if phase=="planning" else self.model_synthesis)
        provider, model = self._parse(model_spec)
        if provider == "anthropic":
            return await self.anthropic.generate(model, params.system, params.prompt, params.max_tokens, params.temperature)
        elif provider == "openai":
            return await self.openai.generate(model, params.system, params.prompt, params.max_tokens, params.temperature)
        else:
            # stubs for together/hf later
            return {"provider":"stub","model":"stub-0","output_text":"(stubbed provider)"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")
        provider, m = self._parse(model)
        if provider == "openai":
            return await self.openai.embed(m, texts)
        raise NotImplementedError("Embedding only wired for OpenAI in step 3.")

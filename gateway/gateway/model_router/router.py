from typing import Optional, Literal, Any
from pydantic import BaseModel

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
    """
    Step-2 stub: returns a deterministic canned response.
    Step-3 will wire actual providers + retries + JSON mode.
    """
    def __init__(self):
        pass

    async def generate(self, params: GenerateParams) -> dict[str, Any]:
        # mimic a provider payload
        text = "Stub: planned weekly meals with safety and preferences applied."
        return {"provider": "stub", "model": "stub-0", "output_text": text}

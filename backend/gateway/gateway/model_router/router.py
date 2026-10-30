from typing import Optional, Literal, Any
from pydantic import BaseModel
import os, asyncio
import time

from .providers.openai import OpenAIClient
from .providers.anthropic import AnthropicClient
from .providers.oss import OSSClient
from .providers.groq import GroqClient
from gateway.observability.spans import aspan
from gateway.observability.metrics import (
    llm_requests_total,
    llm_tokens_total,
    llm_cost_usd_total,
    llm_latency_seconds,
    llm_errors_total,
)
from gateway.observability.logging import get_logger

logger = get_logger(__name__)

ProviderName = Literal["openai","anthropic","groq","together","hf","oss","oss_hf_api","oss_hf_endpoint","oss_tgi","oss_together"]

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
    "planning": ["groq/llama-3.3-70b-versatile", "oss/meta-llama/Llama-3.2-3B-Instruct"],
    "synthesis": ["groq/llama-3.3-70b-versatile", "oss/meta-llama/Llama-3.2-3B-Instruct"],
}

TOKEN_TO_CENT = 0.00005  # coarse estimate; refine later

class ModelRouter:
    def __init__(self):
        self._openai = None
        self._anthropic = None
        self._oss = None
        self._groq: Optional[GroqClient] = None  # lazy-init to avoid error when key missing
        self.model_planning = os.getenv("MODEL_PLANNING", "groq/llama-3.3-70b-versatile")
        self.model_synthesis = os.getenv("MODEL_SYNTHESIS", "groq/llama-3.3-70b-versatile")
        self.token_limit = int(os.getenv("RUN_TOKEN_LIMIT_DEFAULT","2000"))

        # Token tracking for the current run
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0
        self.models_used = {}  # {provider/model: count}

    @property
    def openai(self):
        if self._openai is None:
            self._openai = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        return self._openai

    @property
    def anthropic(self):
        if self._anthropic is None:
            self._anthropic = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
        return self._anthropic

    @property
    def oss(self):
        if self._oss is None:
            self._oss = OSSClient(api_key=os.getenv("HF_API_TOKEN") or os.getenv("TOGETHER_API_KEY"))
        return self._oss

    @property
    def groq(self) -> GroqClient:
        """Lazy-init Groq client so we only fail when actually used without a key."""
        if self._groq is None:
            self._groq = GroqClient()
        return self._groq

    def _parse(self, spec: str) -> tuple[str, str]:
        # "openai/gpt-4o-mini" -> ("openai","gpt-4o-mini")
        parts = spec.split("/", 1)
        if len(parts) == 1:
            return "openai", parts[0]
        return parts[0], parts[1]

    def _cost_ok(self, tokens: int, budget_cents: int) -> bool:
        return tokens * TOKEN_TO_CENT <= budget_cents

    async def _gen_once(self, provider: str, model: str, params: GenerateParams, phase: str = "planning") -> dict[str, Any]:
        start_time = time.perf_counter()

        try:
            async with aspan("llm.generate", provider=provider, model=model):
                llm_requests_total.labels(provider=provider, model=model, phase=phase).inc()

                if provider == "anthropic":
                    result = await self.anthropic.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
                elif provider == "openai":
                    result = await self.openai.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
                elif provider == "groq":
                    result = await self.groq.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
                elif provider.startswith("oss"):
                    result = await self.oss.generate(model, params.system, params.prompt, min(params.max_tokens,self.token_limit), params.temperature)
                else:
                    result = {"provider":"stub","model":"stub-0","output_text":"(stubbed provider)"}

                # Extract token usage from result if available
                usage = result.get("usage", {})
                input_tokens = usage.get("input_tokens", 0) or usage.get("prompt_tokens", 0)
                output_tokens = usage.get("output_tokens", 0) or usage.get("completion_tokens", 0)
                total_tokens = usage.get("total_tokens", 0) or (input_tokens + output_tokens)

                # Track tokens in Prometheus
                if input_tokens > 0:
                    llm_tokens_total.labels(provider=provider, model=model, token_type="input").inc(input_tokens)
                if output_tokens > 0:
                    llm_tokens_total.labels(provider=provider, model=model, token_type="output").inc(output_tokens)
                if total_tokens > 0:
                    llm_tokens_total.labels(provider=provider, model=model, token_type="total").inc(total_tokens)

                # Track tokens in router instance for database persistence
                self.input_tokens += input_tokens
                self.output_tokens += output_tokens
                self.total_tokens += total_tokens

                # Track model usage
                model_key = f"{provider}/{model}"
                self.models_used[model_key] = self.models_used.get(model_key, 0) + 1

                # Estimate cost (rough approximation - should be refined per model)
                cost_usd = total_tokens * TOKEN_TO_CENT / 100
                if cost_usd > 0:
                    llm_cost_usd_total.labels(provider=provider, model=model).inc(cost_usd)

                # Track latency
                duration = time.perf_counter() - start_time
                llm_latency_seconds.labels(provider=provider, model=model).observe(duration)

                # Log structured event
                logger.info(
                    "llm_generate_complete",
                    provider=provider,
                    model=model,
                    phase=phase,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                    cost_usd=round(cost_usd, 6),
                    duration_s=round(duration, 3),
                )

                return result

        except Exception as e:
            # Track error
            error_type = type(e).__name__
            llm_errors_total.labels(provider=provider, model=model, error_type=error_type).inc()

            # M0.2: Capture LLM errors in Sentry with context
            try:
                import sentry_sdk
                sentry_sdk.set_context("llm_request", {
                    "provider": provider,
                    "model": model,
                    "phase": phase,
                    "error_type": error_type,
                })
                sentry_sdk.capture_exception(e)
            except Exception:
                pass

            logger.error(
                "llm_generate_error",
                provider=provider,
                model=model,
                phase=phase,
                error_type=error_type,
                error_message=str(e),
            )
            raise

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
                return await self._gen_once(provider, model, params, phase=phase)
            except Exception as e:
                # try next
                continue
        # last resort
        return {"provider":"stub","model":"stub-0","output_text":"(fell back to stub after failures or budget cap)"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        model = os.getenv("EMBEDDING_MODEL", "openai/text-embedding-3-large")
        provider, m = self._parse(model)
        if provider in ("disabled", "none"):
            return [[0.0] * 1024 for _ in texts]
        async with aspan("llm.embed", model=model):
            if provider == "openai":
                return await self.openai.embed(m, texts)
            elif provider.startswith("oss") or provider == "hf":
                return await self.oss.embed(m, texts)
            return [[0.0] * 1024 for _ in texts]

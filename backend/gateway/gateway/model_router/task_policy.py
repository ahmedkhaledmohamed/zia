"""Explicit policies for tasks migrated to the maintained model runtime."""

import os
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

Task = Literal["meal_selection", "memory_extraction"]
QWEN = "together/Qwen/Qwen3.5-9B"
MEMORY_CANDIDATE = "together/openai/gpt-oss-120b"


@dataclass(frozen=True)
class TextModel:
    context_tokens: int
    input_usd_per_million: Decimal
    output_usd_per_million: Decimal
    reasoning: bool | None = False
    reasoning_effort: str | None = None


# Verified open-weight candidates; catalog prices must be rechecked before paid runs.
# GPT-OSS is an explicit experimental override, not a recommended memory default.
# https://developers.openai.com/api/docs/models/gpt-oss-120b
# https://huggingface.co/Qwen/Qwen3.5-9B
TEXT_MODELS = {
    QWEN: TextModel(262144, Decimal("0.17"), Decimal("0.25")),
    MEMORY_CANDIDATE: TextModel(131072, Decimal("0.15"), Decimal("0.60"), None, "low"),
}


@dataclass(frozen=True)
class TaskPolicy:
    task: Task
    model: str
    max_tokens: int
    timeout_seconds: float = 30.0
    version: str = "2"


def policy_for(task: Task) -> TaskPolicy:
    settings = {
        "meal_selection": ("MODEL_MEAL_SELECTION", 1200),
        "memory_extraction": ("MODEL_MEMORY_EXTRACTION", 1000),
    }
    if task not in settings:
        raise ValueError("Unknown AI task policy")
    variable, max_tokens = settings[task]
    model = os.getenv(variable, QWEN).strip()
    # Extend deliberately after capability/quality checks, never by implicit
    # provider fallback or by inheriting an unrelated global model setting.
    allowed = TEXT_MODELS if task == "memory_extraction" else {QWEN}
    if model not in allowed:
        raise ValueError(f"Unsupported model policy for {task}")
    if task == "memory_extraction" and model == MEMORY_CANDIDATE:
        max_tokens = 2000
    return TaskPolicy(task=task, model=model, max_tokens=max_tokens)


def structured_chat(task: Task, messages: list[dict], schema: dict) -> dict:
    from gateway.agents.llm_runtime import call_llm_chat

    policy = policy_for(task)
    result = call_llm_chat(
        model=policy.model, messages=messages, response_schema=schema,
        schema_name=policy.task, max_tokens=policy.max_tokens,
        timeout_seconds=policy.timeout_seconds, temperature=0,
    )
    return {**result, "model": policy.model, "policy_version": policy.version}

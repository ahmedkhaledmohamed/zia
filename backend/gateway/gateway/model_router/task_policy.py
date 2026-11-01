"""Explicit policies for tasks migrated to the maintained model runtime."""

import os
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

Task = Literal["meal_selection", "memory_extraction", "family_planning", "family_synthesis", "routine_synthesis"]
QWEN = "together/Qwen/Qwen3.5-9B"
GPT_OSS = "together/openai/gpt-oss-120b"
MEMORY_CANDIDATE = GPT_OSS


@dataclass(frozen=True)
class TextModel:
    context_tokens: int
    input_usd_per_million: Decimal
    output_usd_per_million: Decimal
    reasoning: bool | None = False
    reasoning_effort: str | None = None


# Recheck Together catalog rates before paid evaluations or rollout.
TEXT_MODELS = {
    QWEN: TextModel(262144, Decimal("0.17"), Decimal("0.25")),
    GPT_OSS: TextModel(131072, Decimal("0.15"), Decimal("0.60"), None, "low"),
}



@dataclass(frozen=True)
class TaskPolicy:
    task: Task
    model: str
    max_tokens: int
    timeout_seconds: float = 30.0
    version: str = "1"


def policy_for(task: Task) -> TaskPolicy:
    settings = {
        "meal_selection": ("MODEL_MEAL_SELECTION", 1200),
        "memory_extraction": ("MODEL_MEMORY_EXTRACTION", 1000),
        "family_planning": ("MODEL_FAMILY_PLANNING", 800),
        "family_synthesis": ("MODEL_FAMILY_SYNTHESIS", 1200),
        "routine_synthesis": ("MODEL_ROUTINE_SYNTHESIS", 1200),
    }
    if task not in settings:
        raise ValueError("Unknown AI task policy")
    variable, max_tokens = settings[task]
    model = os.getenv(variable, QWEN).strip()
    # Extend deliberately after capability/quality checks, never by implicit
    # provider fallback or by inheriting an unrelated global model setting.
    allowed = TEXT_MODELS if task in {"memory_extraction", "family_synthesis", "routine_synthesis"} else {QWEN}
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


def routed_policy(step: str, intent: str) -> TaskPolicy | None:
    """Migrate a bounded set of family workflows without changing meals or health."""
    if intent not in {"routines", "chores", "generic"}:
        return None
    if step not in {"planner", "synthesis"}:
        raise ValueError("Unknown family generation step")
    task = "family_planning" if step == "planner" else (
        "routine_synthesis" if intent == "routines" else "family_synthesis")
    return policy_for(task)

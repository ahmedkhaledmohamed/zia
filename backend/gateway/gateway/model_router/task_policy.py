"""Explicit policies for tasks migrated to the maintained model runtime."""

import os
from dataclasses import dataclass
from typing import Literal

Task = Literal["meal_selection", "memory_extraction"]
QWEN = "together/Qwen/Qwen3.5-9B"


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
    }
    if task not in settings:
        raise ValueError("Unknown AI task policy")
    variable, max_tokens = settings[task]
    model = os.getenv(variable, QWEN).strip()
    # Extend deliberately after capability/quality checks, never by implicit
    # provider fallback or by inheriting an unrelated global model setting.
    if model != QWEN:
        raise ValueError(f"Unsupported model policy for {task}")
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

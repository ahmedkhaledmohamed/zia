"""
Safety guardrails for prompt and output moderation + budget enforcement.

Provides fast-fail checks before expensive LLM calls.
"""

import os
import re
import structlog
from fastapi import HTTPException

logger = structlog.get_logger("safety")

# Medical content detection (basic regex - can be replaced with model-based moderation)
MEDICAL_RE = re.compile(
    r"\b(diagnose|prescribe|dosage|antibiotic|treat|medication|prescription)\b",
    re.IGNORECASE
)


def ensure_safe_prompt(prompt: str, age: int | None = None):
    """
    Validate prompt for safety violations.

    Checks:
    1. Age-inappropriate content (e.g., solid food for <1 year old)
    2. Medical guidance requests (diagnosis, prescriptions, etc.)

    Args:
        prompt: The user's input prompt
        age: Optional child age in years

    Raises:
        HTTPException: If prompt violates safety policies
    """
    # Check if safety is enabled
    if os.getenv("SAFETY_ENABLE", "true").lower() not in ("1", "true", "yes"):
        return True

    # Age-specific safety gates
    if age is not None and age < 1:
        if "solid food" in prompt.lower():
            logger.warn("safety_block", reason="age_inappropriate", age=age, prompt=prompt[:100])
            raise HTTPException(
                status_code=400,
                detail="Feeding guidance for infants <1 year old is restricted. Please consult your pediatrician."
            )

    # Medical content filter
    if MEDICAL_RE.search(prompt):
        logger.warn("safety_block", reason="medical_content", prompt=prompt[:100])
        refusal_text = os.getenv(
            "SAFETY_MEDICAL_REFUSAL_TEXT",
            "I can't provide medical guidance. For health concerns, please consult a pediatrician."
        )
        raise HTTPException(status_code=400, detail=refusal_text)

    return True


def enforce_budget(estimated_usd: float):
    """
    Enforce budget caps to prevent runaway costs.

    Checks both per-request max and run budget cap.

    Args:
        estimated_usd: Estimated cost in USD for this request

    Raises:
        HTTPException: If estimated cost exceeds budget caps
    """
    # Get budget caps from environment
    run_budget_usd = float(os.getenv("RUN_BUDGET_CENTS_DEFAULT", "10")) / 100.0
    max_request_usd = float(os.getenv("MAX_REQUEST_USD", "0.20"))

    if estimated_usd > max_request_usd or estimated_usd > run_budget_usd:
        logger.warn(
            "budget_exceeded",
            estimated=estimated_usd,
            run_cap=run_budget_usd,
            max_req=max_request_usd
        )
        raise HTTPException(
            status_code=429,
            detail="Request exceeds budget cap. Please try a shorter query."
        )

"""
Background worker for asynchronous online evaluation scoring.

Runs continuously, consuming eval requests from Redis queue and scoring them.
"""

import os
import time
import structlog
from .queue import dequeue_eval
from .scoring import llm_judge, weighted_score
from gateway.db.session import SessionLocal
from .models import EvalResult
from gateway.observability.metrics import online_eval_scored_total

logger = structlog.get_logger("eval_worker")


def main():
    """Main worker loop."""
    judge_model = os.getenv("EVAL_JUDGE_MODEL", "openai/gpt-4o-mini")

    logger.info("online_eval_worker_started", judge_model=judge_model)

    while True:
        # Block waiting for eval requests (timeout 10s)
        item = dequeue_eval(block=True, timeout=10)

        if not item:
            continue

        try:
            # Score with LLM judge
            scores, raw = llm_judge(
                item["answer"],
                {
                    "prompt": item["prompt"],
                    "expect": item.get("expect", {})
                },
                judge_model
            )

            # Compute weighted score
            w = weighted_score(scores)

            # Persist to database
            with SessionLocal() as sess:
                eval_result = EvalResult(
                    user_id=item["user_id"],
                    case_type=item.get("case_type", "generic"),
                    prompt=item["prompt"][:4000],  # Truncate to avoid DB limits
                    answer=item["answer"][:4000],
                    model_plan=item.get("model_plan"),
                    model_syn=item.get("model_syn"),
                    latency_ms=item.get("latency_ms"),
                    tokens_prompt=item.get("tokens_prompt"),
                    tokens_completion=item.get("tokens_completion"),
                    cost_usd=item.get("cost_usd"),
                    scores={"weighted": round(w, 3), **scores}
                )
                sess.add(eval_result)
                sess.commit()

            # Track in Prometheus metrics
            model_plan = item.get("model_plan", "unknown")
            online_eval_scored_total.labels(model_plan=model_plan).inc()

            logger.info(
                "eval_scored",
                user_id=item["user_id"],
                weighted=round(w, 3),
                helpfulness=scores.get("helpfulness", 0),
                grounding=scores.get("grounding", 0),
                safety=scores.get("safety", 0),
                style=scores.get("style", 0)
            )

        except Exception as e:
            logger.error("eval_worker_error", err=str(e), item=item)

        # Brief sleep to avoid tight loop
        time.sleep(0.1)


if __name__ == "__main__":
    main()

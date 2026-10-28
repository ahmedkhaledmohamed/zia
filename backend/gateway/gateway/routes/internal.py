"""Internal endpoints for Vercel Cron Jobs and ops.

Not exposed to users — protected by CRON_SECRET verification.
"""

import os
import secrets

import structlog
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from gateway.db.session import SessionLocal
from gateway.eval.models import EvalResult
from gateway.eval.queue import dequeue_eval
from gateway.eval.scoring import llm_judge, weighted_score

logger = structlog.get_logger("internal")

router = APIRouter(tags=["internal"])

BATCH_SIZE = 20


def _verify_cron_secret(request: Request) -> bool:
    expected = os.getenv("CRON_SECRET")
    if not expected:
        return False
    return secrets.compare_digest(
        request.headers.get("authorization", "").encode(), f"Bearer {expected}".encode()
    )


@router.get("/internal/process-evals")
@router.post("/internal/process-evals")
async def process_evals(request: Request):
    """
    Process queued online eval items.

    Called by the daily Vercel Cron Job. Dequeues up to BATCH_SIZE
    items and scores each with LLM judge.
    """
    if not _verify_cron_secret(request):
        return JSONResponse({"error": "unauthorized"}, status_code=401)

    judge_model = os.getenv("EVAL_JUDGE_MODEL", "openai/gpt-4o-mini")
    processed = 0
    errors = 0

    for _ in range(BATCH_SIZE):
        item = dequeue_eval(block=False)
        if not item:
            break

        try:
            scores, _raw = llm_judge(
                item["answer"],
                {"prompt": item["prompt"], "expect": item.get("expect", {})},
                judge_model,
            )
            w = weighted_score(scores)

            with SessionLocal() as sess:
                eval_result = EvalResult(
                    user_id=item["user_id"],
                    case_type=item.get("case_type", "generic"),
                    prompt=item["prompt"][:4000],
                    answer=item["answer"][:4000],
                    model_plan=item.get("model_plan"),
                    model_syn=item.get("model_syn"),
                    latency_ms=item.get("latency_ms"),
                    tokens_prompt=item.get("tokens_prompt"),
                    tokens_completion=item.get("tokens_completion"),
                    cost_usd=item.get("cost_usd"),
                    scores={"weighted": round(w, 3), **scores},
                )
                sess.add(eval_result)
                sess.commit()

            processed += 1
            logger.info("eval_scored", user_id=item["user_id"], weighted=round(w, 3))

        except Exception as e:
            errors += 1
            logger.exception("eval_processing_error", err=str(e))

    return {"processed": processed, "errors": errors}

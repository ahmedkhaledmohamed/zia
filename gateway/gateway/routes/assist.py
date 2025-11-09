from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time, os, random
from datetime import datetime, timezone
from pydantic import BaseModel
import redis

from gateway.db.session import SessionLocal
from gateway.db.models import RunMetric, AgentRun
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream, plan_chores_stream, plan_routines_stream
from gateway.safety.engine import precheck, postcheck
from gateway.rate_limit import rate_limiter
from gateway.usage_limits import check_user_quota

# Step 14: Experiments, guardrails, online eval
from gateway.experiments.config import load_experiments
from gateway.experiments.bucketer import bucket
from gateway.safety.moderation import ensure_safe_prompt, enforce_budget
from gateway.eval.queue import enqueue_eval
from gateway.observability.metrics import experiment_assignments_total, moderation_blocks_total, cost_total_usd_today

router = APIRouter(tags=["assist"])

# Load experiments at module level
EXPERIMENTS = load_experiments()
ONLINE_EVAL_SAMPLE_PCT = float(os.getenv("ONLINE_EVAL_SAMPLE_PCT", "0.05"))

# Step 15: Redis helper for cost tracking
def _redis():
    """Get Redis client for cost tracking."""
    return redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)

def _incr_cost(cost_usd: float):
    """Increment daily cost counter in Redis and update Prometheus gauge."""
    try:
        k = "cost:" + datetime.now(timezone.utc).strftime("%Y-%m-%d")
        r = _redis()
        new_total = r.incrbyfloat(k, round(cost_usd, 6))
        # Update Prometheus gauge with new total
        cost_total_usd_today.set(float(new_total))
    except Exception:
        pass  # Don't fail requests if Redis cost tracking fails

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class AssistIn(BaseModel):
    user_id: int
    goal: str
    mode: str | None = None  # "meals" | "chores" | "routines"
    budget_cents: int | None = None

@router.post("/assist/stream", dependencies=[Depends(rate_limiter)])
async def assist_stream(inp: AssistIn = Body(...), db: Session = Depends(get_db)):
    context = build_context(db=db, user_id=inp.user_id, domains=[inp.mode] if inp.mode else [])
    budget = inp.budget_cents or int(os.getenv("RUN_BUDGET_CENTS_DEFAULT","10"))

    # Safety precheck
    pc = precheck(inp.mode or "", context.get("profile",{}), inp.goal)
    if not pc["ok"]:
        async def refusal_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({"event":"refusal","data":pc["refusal_text"]})
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(refusal_gen(), media_type="text/event-stream")

    # Step 14: Safety guardrails (medical content, budget enforcement)
    try:
        profile = context.get("profile", {})
        user_age = profile.get("age")
        ensure_safe_prompt(inp.goal, age=user_age)

        # Budget enforcement (convert cents to USD)
        max_budget_usd = budget / 100.0
        enforce_budget(max_budget_usd)
    except Exception as e:
        # Guardrail blocked the request - track in metrics
        error_msg = str(e.detail if hasattr(e, 'detail') else e)

        # Determine block reason for metrics
        if "medical" in error_msg.lower():
            moderation_blocks_total.labels(reason="medical").inc()
        elif "budget" in error_msg.lower() or "cap" in error_msg.lower():
            moderation_blocks_total.labels(reason="budget_exceeded").inc()
        elif "age" in error_msg.lower():
            moderation_blocks_total.labels(reason="age_inappropriate").inc()
        else:
            moderation_blocks_total.labels(reason="other").inc()

        async def guardrail_refusal_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({"event":"refusal","data":error_msg})
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(guardrail_refusal_gen(), media_type="text/event-stream")

    # Usage quota check
    quota_status = check_user_quota(db, inp.user_id)
    if not quota_status["allowed"]:
        async def quota_exceeded_gen():
            yield json.dumps({"event":"context","data":context})
            yield json.dumps({
                "event":"quota_exceeded",
                "data":{
                    "message": f"Monthly quota exceeded. You've used {quota_status['used']}/{quota_status['quota']} requests.",
                    "quota": quota_status["quota"],
                    "used": quota_status["used"],
                    "reset_date": quota_status["reset_date"]
                }
            })
            yield json.dumps({"event":"done","elapsed_ms": 0})
        return StreamingResponse(quota_exceeded_gen(), media_type="text/event-stream")

    # Step 14: Experiment bucketing for model selection
    variant = "A"  # Default
    model_plan = os.getenv("MODEL_PLANNING", "anthropic/claude-3-5-sonnet-latest")
    model_syn = os.getenv("MODEL_SYNTHESIS", "openai/gpt-4o-mini")

    if "plan_model_ab" in EXPERIMENTS:
        exp = EXPERIMENTS["plan_model_ab"]
        variant = bucket(inp.user_id, exp)

        # Track experiment assignment in metrics
        experiment_assignments_total.labels(experiment=exp.key, variant=variant).inc()

        if variant == "B":
            # Override with variant B models
            model_plan = os.getenv("MODEL_PLANNING_B", model_plan)
            model_syn = os.getenv("MODEL_SYNTHESIS_B", model_syn)

    # Create router with potentially overridden models
    router_instance = ModelRouter()
    router_instance.model_planning = model_plan
    router_instance.model_synthesis = model_syn

    async def event_gen():
        start = time.perf_counter()
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.05)

        # Track final answer for eval sampling
        final_answer = ""

        mode = (inp.mode or "meals").lower()
        if mode == "meals":
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, router_instance):
                # postcheck only for final text events
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final" and "plan_text" in data["data"]:
                        chk = postcheck(mode, data["data"]["plan_text"])
                        data["data"]["plan_text"] = chk["text"]
                        final_answer = chk["text"]  # Capture for eval
                        ev = json.dumps(data)
                except Exception:
                    pass
                yield ev
        elif mode == "chores":
            async for ev in plan_chores_stream(pc["goal_sanitized"], context, router_instance):
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final":
                        final_answer = data["data"].get("summary", "")
                except Exception:
                    pass
                yield ev
        elif mode == "routines":
            async for ev in plan_routines_stream(pc["goal_sanitized"], context, router_instance):
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final":
                        final_answer = json.dumps(data["data"])
                except Exception:
                    pass
                yield ev
        else:
            yield json.dumps({"event":"token","data":"Unknown mode; defaulting to meals."})
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, router_instance):
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final" and "plan_text" in data["data"]:
                        final_answer = data["data"]["plan_text"]
                except Exception:
                    pass
                yield ev

        elapsed = int((time.perf_counter()-start)*1000)

        # Calculate cost from actual token usage
        cost_cents = max(1, int(router_instance.total_tokens * 0.00005))

        # Step 15: Track daily cost in Redis
        _incr_cost(cost_cents / 100.0)

        # Persist agent run with token tracking
        try:
            agent_run = AgentRun(
                user_id=inp.user_id,
                graph=mode,
                state={"goal": inp.goal, "mode": mode},
                cost_cents=cost_cents,
                duration_ms=elapsed,
                input_tokens=router_instance.input_tokens,
                output_tokens=router_instance.output_tokens,
                total_tokens=router_instance.total_tokens,
                models_used=router_instance.models_used
            )
            with SessionLocal() as s:
                s.add(agent_run)
                s.commit()
                s.refresh(agent_run)
                run_id = agent_run.id

            # Also persist run metric for backwards compatibility
            rm = RunMetric(
                run_id=run_id,
                latency_ms=elapsed,
                cost_cents=cost_cents,
                model_meta={"mode": mode, "tokens": router_instance.total_tokens}
            )
            with SessionLocal() as s:
                s.add(rm)
                s.commit()
        except Exception as e:
            # Log but don't fail the request
            import traceback
            traceback.print_exc()

        # Step 14: Online eval sampling (5% of requests)
        try:
            if final_answer and random.random() < ONLINE_EVAL_SAMPLE_PCT:
                eval_payload = {
                    "user_id": inp.user_id,
                    "case_type": mode,
                    "prompt": inp.goal,
                    "answer": final_answer,
                    "model_plan": model_plan,
                    "model_syn": model_syn,
                    "latency_ms": elapsed,
                    "tokens_prompt": router_instance.input_tokens,
                    "tokens_completion": router_instance.output_tokens,
                    "cost_usd": cost_cents / 100.0,
                    "expect": {}  # Could add domain-specific expectations
                }
                enqueue_eval(eval_payload)
        except Exception as e:
            # Don't fail request if eval sampling fails
            import traceback
            traceback.print_exc()

        yield json.dumps({"event":"done","elapsed_ms": elapsed})
    return StreamingResponse(event_gen(), media_type="text/event-stream")

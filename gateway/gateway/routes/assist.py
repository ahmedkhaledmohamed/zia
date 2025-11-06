from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time, os
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.db.models import RunMetric, AgentRun
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream, plan_chores_stream, plan_routines_stream
from gateway.safety.engine import precheck, postcheck
from gateway.rate_limit import rate_limiter
from gateway.usage_limits import check_user_quota

router = APIRouter(tags=["assist"])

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

    router_instance = ModelRouter()

    async def event_gen():
        start = time.perf_counter()
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.05)

        mode = (inp.mode or "meals").lower()
        if mode == "meals":
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, router_instance):
                # postcheck only for final text events
                try:
                    data = json.loads(ev)
                    if data.get("event") == "final" and "plan_text" in data["data"]:
                        chk = postcheck(mode, data["data"]["plan_text"])
                        data["data"]["plan_text"] = chk["text"]
                        ev = json.dumps(data)
                except Exception:
                    pass
                yield ev
        elif mode == "chores":
            async for ev in plan_chores_stream(pc["goal_sanitized"], context, router_instance):
                yield ev
        elif mode == "routines":
            async for ev in plan_routines_stream(pc["goal_sanitized"], context, router_instance):
                yield ev
        else:
            yield json.dumps({"event":"token","data":"Unknown mode; defaulting to meals."})
            async for ev in plan_meals_stream(pc["goal_sanitized"], context, router_instance):
                yield ev

        elapsed = int((time.perf_counter()-start)*1000)

        # Calculate cost from actual token usage
        cost_cents = max(1, int(router_instance.total_tokens * 0.00005))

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

        yield json.dumps({"event":"done","elapsed_ms": elapsed})
    return StreamingResponse(event_gen(), media_type="text/event-stream")

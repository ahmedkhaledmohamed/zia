from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import asyncio, json, time
from pydantic import BaseModel

from gateway.db.session import SessionLocal
from gateway.context.builder import build_context
from gateway.model_router import ModelRouter, GenerateParams
from gateway.orchestrator.simple_planner import plan_meals_stream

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
    budget_cents: int = 5

@router.post("/assist/stream")
async def assist_stream(inp: AssistIn = Body(...), db: Session = Depends(get_db)):
    context = build_context(db=db, user_id=inp.user_id, domains=[inp.mode] if inp.mode else [])
    router_instance = ModelRouter()

    async def event_gen():
        start = time.perf_counter()
        # Step 1: stream context snapshot
        yield json.dumps({"event":"context","data":context})
        await asyncio.sleep(0.1)

        if inp.mode == "meals":
            # Step 2: run meal planner with tool calls
            async for ev in plan_meals_stream(inp.goal, context, router_instance):
                yield ev
        else:
            # default stub for other modes
            for token in ["Planning...", " Retrieving...", " Consolidating..."]:
                await asyncio.sleep(0.3)
                yield json.dumps({"event":"token","data":token})
            out = await router_instance.generate(GenerateParams(prompt=f"{inp.goal}\n{context}"))
            yield json.dumps({"event":"final","data":out})

        yield json.dumps({"event":"done","elapsed_ms": int((time.perf_counter()-start)*1000)})
    return StreamingResponse(event_gen(), media_type="text/event-stream")

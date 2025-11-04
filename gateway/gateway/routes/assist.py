from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio, json, time

router = APIRouter()

@router.post("/assist/stream")
async def assist_stream():
    async def event_gen():
        # demo stream: token chunks + done
        for token in ["Planning weekly meals...", " Fetching recipes...", " Consolidating list..."]:
            await asyncio.sleep(0.5)
            yield json.dumps({"event":"token","data":token})
        yield json.dumps({"event":"done","elapsed_ms": int(1000*time.perf_counter())})
    return StreamingResponse(event_gen(), media_type="text/event-stream")

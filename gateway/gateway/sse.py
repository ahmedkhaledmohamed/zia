from fastapi import Response
from typing import AsyncIterator

def sse_response(gen: AsyncIterator[str]) -> Response:
    async def body():
        async for chunk in gen:
            yield f"data: {chunk}\n\n"
    return Response(content=body(), media_type="text/event-stream")

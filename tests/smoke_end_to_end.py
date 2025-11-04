import json, asyncio
import httpx
import pytest

@pytest.mark.asyncio
async def test_meals_stream():
    async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
        r = await client.post("/v1/assist/stream", json={"user_id":1,"goal":"Plan dinners next week kid-friendly, avoid nuts","mode":"meals"})
        assert r.status_code == 200

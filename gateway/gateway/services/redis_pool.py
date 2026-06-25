"""Shared Redis connection factory.

Provides singleton sync and async Redis clients so all modules share
connections instead of each creating their own via redis.from_url().
Module-level singletons persist across warm invocations in serverless
(Fluid Compute reuses instances).
"""

import os

import redis as _redis_sync


_sync_client: _redis_sync.Redis | None = None
_async_client = None


def _url() -> str:
    return os.getenv("REDIS_URL", "redis://redis:6379/0")


def get_redis() -> _redis_sync.Redis:
    global _sync_client
    if _sync_client is None:
        _sync_client = _redis_sync.from_url(_url(), decode_responses=True)
    return _sync_client


async def get_async_redis():
    global _async_client
    if _async_client is None:
        import redis.asyncio as aredis
        _async_client = await aredis.from_url(_url(), decode_responses=True)
    return _async_client

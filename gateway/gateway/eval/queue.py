"""
Redis-based queue for asynchronous online evaluation.
"""

import json
import os
import redis


def get_redis():
    """Get Redis client."""
    url = os.getenv("REDIS_URL")
    return redis.from_url(url, decode_responses=True)


def enqueue_eval(payload: dict):
    """
    Enqueue an eval request for asynchronous processing.

    Args:
        payload: Dict containing user_id, prompt, answer, metadata, etc.
    """
    r = get_redis()
    r.lpush("online_eval_queue", json.dumps(payload))


def dequeue_eval(block=True, timeout=5):
    """
    Dequeue an eval request for processing.

    Args:
        block: Whether to block waiting for items
        timeout: Max seconds to wait (if blocking)

    Returns:
        Dict payload or None if queue is empty
    """
    r = get_redis()

    if block:
        item = r.brpop("online_eval_queue", timeout=timeout)
        if item:
            _, data = item
            return json.loads(data)
        return None
    else:
        data = r.rpop("online_eval_queue")
        return json.loads(data) if data else None

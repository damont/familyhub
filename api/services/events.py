"""Publish events (facts about what happened) to a Redis Stream for the worker.

The API never waits for the worker. If Redis is down the event is dropped with a
warning; the worker's periodic sweep picks the work up later from the database,
which stays the source of truth.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Optional

from redis.asyncio import Redis

logger = logging.getLogger(__name__)

_redis: Optional[Redis] = None
STREAM_MAXLEN = 1000  # keep the stream small; events are hints, the database is the truth


async def init_events(redis_url: str) -> None:
    global _redis
    _redis = Redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=3, socket_timeout=5)
    logger.info("Event bus ready")


async def close_events() -> None:
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None


def set_redis(client: Optional[Redis]) -> None:
    """For tests."""
    global _redis
    _redis = client


async def publish(topic: str, data: dict) -> None:
    if _redis is None:
        logger.warning("Event bus not initialised, dropping event: %s", topic)
        return
    payload = {"data": json.dumps(data), "published_at": datetime.now(timezone.utc).isoformat()}
    try:
        await _redis.xadd(topic, payload, maxlen=STREAM_MAXLEN, approximate=True)
    except Exception as exc:  # Redis down must never fail a request
        logger.warning("Could not publish %s (%s); the worker sweep will find the work", topic, type(exc).__name__)

import asyncio
import json
import logging
import os
import time

from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from api.config import get_settings
from api.main import DOCUMENT_MODELS
from api.services import imports as import_service
from api.services import vision
from worker import handlers  # noqa: F401  (importing registers the handlers)
from worker.registry import HANDLERS

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("worker")

GROUP = "workers"
SWEEP_EVERY_SECONDS = 300


async def process(topic: str, data: dict) -> None:
    for handler in HANDLERS.get(topic, []):
        await handler(data)


async def sweep() -> None:
    """Pick up photo imports no event reached us for (worker was down, Redis was down, key added later)."""
    if not vision.enabled():
        return
    for import_id in await import_service.waiting_image_import_ids():
        logger.info("Sweep: reading import %s", import_id)
        await import_service.auto_read(import_id)


async def run_worker(redis_url: str, consumer: str = "worker-1") -> None:
    redis = Redis.from_url(redis_url, decode_responses=True, socket_keepalive=True)
    topics = list(HANDLERS.keys())
    for topic in topics:
        try:
            await redis.xgroup_create(topic, GROUP, id="0", mkstream=True)
        except Exception:
            pass  # group already exists
    logger.info("Worker started, listening on: %s", ", ".join(topics))

    last_sweep = float("-inf")
    while True:
        if time.monotonic() - last_sweep >= SWEEP_EVERY_SECONDS:
            last_sweep = time.monotonic()
            try:
                await sweep()
            except Exception:
                logger.exception("Sweep failed")
        try:
            results = await redis.xreadgroup(GROUP, consumer, {t: ">" for t in topics}, count=10, block=5000)
        except (RedisTimeoutError, RedisConnectionError):
            await asyncio.sleep(2)
            continue
        for topic, messages in results or []:
            for message_id, fields in messages:
                try:
                    await process(topic, json.loads(fields["data"]))
                except Exception:
                    logger.exception("Failed to process %s message %s", topic, message_id)
                # Always acknowledge: a failed read is recorded on the import (Try again), not retried blindly.
                await redis.xack(topic, GROUP, message_id)


async def main() -> None:
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongodb_url)
    await init_beanie(database=client[settings.mongodb_db_name], document_models=DOCUMENT_MODELS)
    await run_worker(os.environ.get("REDIS_URL", settings.redis_url))


if __name__ == "__main__":
    asyncio.run(main())

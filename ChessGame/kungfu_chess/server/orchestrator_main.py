"""Orchestrator process entry point. # pragma: no cover"""
import asyncio
import logging
import os

from kungfu_chess.server.orchestrator_service import OrchestratorNode
from kungfu_chess.server.redis_config import REDIS_URL, SHARD_COUNT
from kungfu_chess.server.shard_registry import RedisShardRegistry
from kungfu_chess.server.health_server import serve_health

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(name)s] %(levelname)s %(message)s")


async def run() -> None:
    import redis
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    registry = RedisShardRegistry(r, SHARD_COUNT)
    node = OrchestratorNode(r, registry, SHARD_COUNT)
    await node.start()
    await asyncio.gather(
        asyncio.Future(),
        serve_health(),
    )


if __name__ == "__main__":
    asyncio.run(run())

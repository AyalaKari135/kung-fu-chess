"""Shard process entry point. # pragma: no cover"""
import asyncio
import logging
import os

from kungfu_chess.server.shard_service import ShardNode
from kungfu_chess.server.redis_config import REDIS_URL
from kungfu_chess.server.health_server import serve_health

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(name)s] %(levelname)s %(message)s")

SHARD_ID = int(os.getenv("SHARD_ID", "0"))


async def run() -> None:
    import redis
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    node = ShardNode(r, SHARD_ID)
    await node.start()
    await asyncio.gather(
        asyncio.Future(),
        serve_health(),
    )


if __name__ == "__main__":
    asyncio.run(run())

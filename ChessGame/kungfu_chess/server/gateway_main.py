"""Gateway process entry point. # pragma: no cover"""
import asyncio
import logging
import os

import websockets

from kungfu_chess.server.distributed_gateway import DistributedGateway
from kungfu_chess.server.redis_config import REDIS_URL, SHARD_COUNT
from kungfu_chess.server.shard_registry import RedisShardRegistry

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(name)s] %(levelname)s %(message)s")

PORT = int(os.getenv("GATEWAY_WS_PORT", "8765"))


async def run() -> None:
    import redis
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    registry = RedisShardRegistry(r, SHARD_COUNT)
    gw = DistributedGateway(r, registry)
    await gw.start()
    async with websockets.serve(gw.handle_client, "0.0.0.0", PORT,
                                process_request=gw.process_request):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(run())

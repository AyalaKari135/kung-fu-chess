import os

REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
SHARD_COUNT: int = int(os.getenv("SHARD_COUNT", "2"))

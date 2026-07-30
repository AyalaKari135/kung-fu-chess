from __future__ import annotations

from abc import ABC, abstractmethod


class ShardRegistry(ABC):
    """Assigns games to shards and remembers the assignment permanently."""

    @abstractmethod
    def assign(self, game_id: str) -> int:
        """Return the shard for game_id, creating the assignment if needed."""

    @abstractmethod
    def get(self, game_id: str) -> int | None:
        """Return the shard for game_id, or None if not yet assigned."""


class InMemoryShardRegistry(ShardRegistry):
    def __init__(self, shard_count: int = 2) -> None:
        self._shard_count = shard_count
        self._counter = 0
        self._assignments: dict[str, int] = {}

    def assign(self, game_id: str) -> int:
        if game_id not in self._assignments:
            self._assignments[game_id] = self._counter % self._shard_count
            self._counter += 1
        return self._assignments[game_id]

    def get(self, game_id: str) -> int | None:
        return self._assignments.get(game_id)


class RedisShardRegistry(ShardRegistry):
    """
    Uses Redis INCR for round-robin counter and SET NX for permanent assignment,
    so concurrent orchestrator replicas always agree on the same shard for a game.
    """

    def __init__(self, redis_client, shard_count: int = 2) -> None:
        self._r = redis_client
        self._shard_count = shard_count

    def _assignment_key(self, game_id: str) -> str:
        return f"shard:game:{game_id}"

    def assign(self, game_id: str) -> int:
        key = self._assignment_key(game_id)
        existing = self._r.get(key)
        if existing is not None:
            return int(existing)
        shard_id = int(self._r.incr("shard:counter")) % self._shard_count
        # SET NX — if a race already wrote a value, keep theirs
        self._r.set(key, shard_id, nx=True)
        return int(self._r.get(key))

    def get(self, game_id: str) -> int | None:
        val = self._r.get(self._assignment_key(game_id))
        return int(val) if val is not None else None

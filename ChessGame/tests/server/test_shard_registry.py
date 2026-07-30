"""
Contract tests for ShardRegistry.
RedisShardRegistry is tested against fakeredis (pure-Python Redis reimplementation).
No real Redis server is required.
"""
import threading
import pytest

try:
    import fakeredis
    HAS_FAKEREDIS = True
except ImportError:
    HAS_FAKEREDIS = False

from kungfu_chess.server.shard_registry import InMemoryShardRegistry, RedisShardRegistry


# ── Contract ─────────────────────────────────────────────────────────────────

class ShardRegistryContract:
    """Shared tests run against every ShardRegistry implementation."""

    def make_registry(self) -> object:
        raise NotImplementedError

    def test_assign_returns_valid_shard(self):
        reg = self.make_registry()
        shard = reg.assign("g1")
        assert 0 <= shard < 2

    def test_assign_is_idempotent(self):
        reg = self.make_registry()
        assert reg.assign("g1") == reg.assign("g1")

    def test_get_returns_none_before_assign(self):
        reg = self.make_registry()
        assert reg.get("unknown") is None

    def test_get_returns_assigned_shard(self):
        reg = self.make_registry()
        shard = reg.assign("g2")
        assert reg.get("g2") == shard

    def test_round_robin_across_games(self):
        reg = self.make_registry()
        shards = [reg.assign(f"g{i}") for i in range(4)]
        # with 2 shards, both 0 and 1 must appear
        assert set(shards) == {0, 1}

    def test_different_games_get_independent_assignments(self):
        reg = self.make_registry()
        reg.assign("g1")
        reg.assign("g2")
        assert reg.get("g1") is not None
        assert reg.get("g2") is not None


# ── InMemory ─────────────────────────────────────────────────────────────────

class TestInMemoryShardRegistry(ShardRegistryContract):
    def make_registry(self):
        return InMemoryShardRegistry(shard_count=2)


# ── Redis ─────────────────────────────────────────────────────────────────────

@pytest.mark.skipif(not HAS_FAKEREDIS, reason="fakeredis not installed")
class TestRedisShardRegistry(ShardRegistryContract):
    def make_registry(self):
        client = fakeredis.FakeRedis()
        return RedisShardRegistry(client, shard_count=2)


@pytest.mark.skipif(not HAS_FAKEREDIS, reason="fakeredis not installed")
def test_redis_race_first_assignment_wins():
    """
    Two threads call assign() for the same game_id simultaneously.
    SET NX guarantees both see the same shard in the end.
    """
    server = fakeredis.FakeServer()

    results = []
    barrier = threading.Barrier(2)

    def worker():
        client = fakeredis.FakeRedis(server=server)
        reg = RedisShardRegistry(client, shard_count=2)
        barrier.wait()
        results.append(reg.assign("race_game"))

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start(); t2.start()
    t1.join(); t2.join()

    assert results[0] == results[1], "Both threads must agree on the same shard"

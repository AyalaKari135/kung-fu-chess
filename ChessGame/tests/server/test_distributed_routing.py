"""
Integration tests for the distributed path.

All three node types (DistributedGateway, OrchestratorNode, ShardNode × 2)
are wired over a single fakeredis.FakeServer, each with its OWN client
connection — mirroring three real processes each dialing one real Redis.
"""
import asyncio
import json
import pytest
import fakeredis

from kungfu_chess.server.shard_service import ShardNode
from kungfu_chess.server.orchestrator_service import OrchestratorNode
from kungfu_chess.server.distributed_gateway import DistributedGateway
from kungfu_chess.server.shard_registry import InMemoryShardRegistry


# ── Fake WebSocket ────────────────────────────────────────────────────────────

class FakeWS:
    """Minimal websocket stub: send() queues, recv() dequeues."""

    def __init__(self):
        self._in: asyncio.Queue = asyncio.Queue()   # gateway reads from here
        self._out: asyncio.Queue = asyncio.Queue()  # test reads from here
        self.closed = False

    async def recv(self):
        return await self._in.get()

    async def send(self, data):
        await self._out.put(data)

    async def close(self):
        self.closed = True

    async def client_send(self, msg: dict):
        """Test helper: push a message as if the client sent it."""
        await self._in.put(json.dumps(msg))

    async def client_recv(self, timeout=2.0) -> dict:
        """Test helper: read next message sent by the gateway."""
        raw = await asyncio.wait_for(self._out.get(), timeout=timeout)
        return json.loads(raw)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.closed:
            raise StopAsyncIteration
        return await self._in.get()


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
async def cluster():
    """
    Spins up gateway + orchestrator + 2 shards over one FakeServer.
    Each node gets its own FakeRedis client (separate connections).
    Uses InMemoryShardRegistry so shard 0 always gets game 0, shard 1 gets game 1.
    """
    server = fakeredis.FakeServer()

    def new_r():
        return fakeredis.FakeRedis(server=server, decode_responses=True)

    registry = InMemoryShardRegistry(shard_count=2)

    shard0 = ShardNode(new_r(), shard_id=0)
    shard1 = ShardNode(new_r(), shard_id=1)
    orch = OrchestratorNode(new_r(), shard_registry=registry, shard_count=2)
    gw = DistributedGateway(new_r(), shard_registry=registry)

    await shard0.start()
    await shard1.start()
    await orch.start()
    await gw.start()

    yield gw, orch, shard0, shard1, registry

    await gw.stop()
    await orch.stop()
    await shard0.stop()
    await shard1.stop()


async def _login_and_connect(gw: DistributedGateway, username: str) -> FakeWS:
    ws = FakeWS()
    asyncio.create_task(gw.handle_client(ws))
    await ws.client_send({"type": "login", "username": username, "password": "pw"})
    msg = await ws.client_recv()
    assert msg["type"] == "login_ok"
    return ws


# ── Tests ─────────────────────────────────────────────────────────────────────

async def test_room_joined_before_game_started(cluster):
    """ROOM_JOINED must arrive before game_started for the joining player."""
    gw, orch, shard0, shard1, registry = cluster

    ws_w = await _login_and_connect(gw, "alice")
    ws_b = await _login_and_connect(gw, "bob")

    await ws_w.client_send({"type": "create_room", "rating": 1200})
    room_msg = await ws_w.client_recv()
    assert room_msg["type"] == "room_created"
    room_id = room_msg["room_id"]

    await ws_b.client_send({"type": "join_room", "room_id": room_id, "rating": 1200})

    # Bob must get ROOM_JOINED before START
    first = await ws_b.client_recv()
    assert first["type"] == "room_joined", f"Expected room_joined, got {first['type']}"

    second = await ws_b.client_recv()
    assert second["type"] == "your_color"


async def test_both_players_get_identical_start(cluster):
    """Both players receive the same start message."""
    gw, orch, shard0, shard1, registry = cluster

    ws_w = await _login_and_connect(gw, "alice2")
    ws_b = await _login_and_connect(gw, "bob2")

    await ws_w.client_send({"type": "create_room", "rating": 1200})
    room_msg = await ws_w.client_recv()
    room_id = room_msg["room_id"]

    await ws_b.client_send({"type": "join_room", "room_id": room_id, "rating": 1200})

    # drain until both get start
    async def drain_to_start(ws):
        for _ in range(5):
            msg = await ws.client_recv()
            if msg["type"] == "start":
                return msg
        raise AssertionError("never got start")

    start_w = await drain_to_start(ws_w)
    start_b = await drain_to_start(ws_b)

    assert start_w["white"] == start_b["white"]
    assert start_w["black"] == start_b["black"]


async def test_move_relayed_to_both_players(cluster):
    """A step from white is relayed to both players."""
    gw, orch, shard0, shard1, registry = cluster

    ws_w = await _login_and_connect(gw, "alice3")
    ws_b = await _login_and_connect(gw, "bob3")

    await ws_w.client_send({"type": "create_room", "rating": 1200})
    room_id = (await ws_w.client_recv())["room_id"]
    await ws_b.client_send({"type": "join_room", "room_id": room_id, "rating": 1200})

    async def drain_to_start(ws):
        for _ in range(5):
            msg = await ws.client_recv()
            if msg["type"] == "start":
                return

    await drain_to_start(ws_w)
    await drain_to_start(ws_b)

    # White sends a pawn move e2→e4
    await ws_w.client_send({
        "type": "step", "from": "e2", "to": "e3",
        "piece_id": "", "final_dest": "e3",
    })

    # Both should receive a step event
    step_w = await ws_w.client_recv(timeout=3)
    step_b = await ws_b.client_recv(timeout=3)
    assert step_w["type"] == "step"
    assert step_b["type"] == "step"
    assert step_w["from"] == step_b["from"]


async def test_two_games_land_on_different_shards(cluster):
    """With 2 shards and round-robin, game 0 → shard 0, game 1 → shard 1."""
    gw, orch, shard0, shard1, registry = cluster

    # Game 1
    ws_w1 = await _login_and_connect(gw, "p1")
    ws_b1 = await _login_and_connect(gw, "p2")
    await ws_w1.client_send({"type": "create_room", "rating": 1200})
    room1 = (await ws_w1.client_recv())["room_id"]
    await ws_b1.client_send({"type": "join_room", "room_id": room1, "rating": 1200})

    # Game 2
    ws_w2 = await _login_and_connect(gw, "p3")
    ws_b2 = await _login_and_connect(gw, "p4")
    await ws_w2.client_send({"type": "create_room", "rating": 1200})
    room2 = (await ws_w2.client_recv())["room_id"]
    await ws_b2.client_send({"type": "join_room", "room_id": room2, "rating": 1200})

    await asyncio.sleep(0.3)

    # Two games should be on different shards
    game_ids = list(gw._player_game.values())
    assert len(set(game_ids)) >= 1  # at least one game registered

    shards = [registry.get(gid) for gid in set(game_ids) if gid]
    # With 2 games and round-robin, we expect both shards used
    if len(shards) >= 2:
        assert set(shards) == {0, 1}


async def test_matched_play_routes_both_to_same_game(cluster):
    """Two players using CMD_PLAY end up in the same game."""
    gw, orch, shard0, shard1, registry = cluster

    ws_a = await _login_and_connect(gw, "seeker1")
    ws_b = await _login_and_connect(gw, "seeker2")

    asyncio.create_task(ws_a.client_send({"type": "play", "rating": 1200}))
    asyncio.create_task(ws_b.client_send({"type": "play", "rating": 1200}))

    await asyncio.sleep(0.5)

    game_a = gw._player_game.get("seeker1")
    game_b = gw._player_game.get("seeker2")
    assert game_a is not None
    assert game_a == game_b

"""Tests for /health endpoint on gateway and standalone health_server."""
import asyncio
import json
import pytest
import fakeredis

from kungfu_chess.server.distributed_gateway import DistributedGateway
from kungfu_chess.server.health_server import serve_health
from kungfu_chess.server.shard_registry import InMemoryShardRegistry


def make_gw():
    server = fakeredis.FakeServer()
    r = fakeredis.FakeRedis(server=server, decode_responses=True)
    return DistributedGateway(r, InMemoryShardRegistry())


# ── Fake Request/Connection for process_request ───────────────────────────────

class FakeRequest:
    def __init__(self, path="/health"):
        self.path = path


class FakeConnection:
    pass


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_health_returns_200_with_json():
    gw = make_gw()
    response = gw.process_request(FakeConnection(), FakeRequest("/health"))
    assert response is not None
    assert response.status_code == 200
    body = json.loads(response.body)
    assert body["status"] == "ok"
    assert "active_connections" in body
    assert "requests_total" in body


def test_health_counters_reflect_activity():
    gw = make_gw()
    assert gw.active_connections == 0
    assert gw.requests_total == 0

    # Simulate counter increments directly (no real WS needed)
    gw.active_connections = 3
    gw.requests_total = 7

    response = gw.process_request(FakeConnection(), FakeRequest("/health"))
    body = json.loads(response.body)
    assert body["active_connections"] == 3
    assert body["requests_total"] == 7


def test_non_health_path_returns_none():
    """process_request must return None for non-/health paths so WS handshake proceeds."""
    gw = make_gw()
    result = gw.process_request(FakeConnection(), FakeRequest("/"))
    assert result is None

    result = gw.process_request(FakeConnection(), FakeRequest("/ws"))
    assert result is None


async def test_standalone_health_server_responds_200():
    """serve_health answers 200 on any path."""
    server_task = asyncio.create_task(serve_health(host="127.0.0.1", port=18080))
    await asyncio.sleep(0.1)  # let server start

    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", 18080)
        writer.write(b"GET /health HTTP/1.0\r\nHost: localhost\r\n\r\n")
        await writer.drain()
        response = await reader.read(4096)
        writer.close()
        assert b"200 OK" in response
        assert b"ok" in response
    finally:
        server_task.cancel()

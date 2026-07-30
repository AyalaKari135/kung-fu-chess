"""Unit tests for RedisRequestClient / RedisResponder."""
import asyncio
import pytest
import fakeredis

from kungfu_chess.server.redis_rpc import RedisRequestClient, RedisResponder


def make_redis():
    server = fakeredis.FakeServer()
    return fakeredis.FakeRedis(server=server, decode_responses=True), server


@pytest.fixture
def redis_pair():
    server = fakeredis.FakeServer()
    client = fakeredis.FakeRedis(server=server, decode_responses=True)
    client2 = fakeredis.FakeRedis(server=server, decode_responses=True)
    return client, client2, server


@pytest.mark.asyncio
async def test_round_trip(redis_pair):
    r_client, r_server, _ = redis_pair

    async def echo(msg):
        return {"echo": msg.get("value")}

    responder = RedisResponder(r_server, "test.inbox", echo)
    await responder.start()

    rpc = RedisRequestClient(r_client)
    await rpc.start()

    result = await rpc.call("test.inbox", {"value": "hello"})
    assert result["echo"] == "hello"

    await rpc.stop()
    await responder.stop()


@pytest.mark.asyncio
async def test_concurrent_calls_dont_cross_deliver(redis_pair):
    r_client, r_server, _ = redis_pair

    async def handler(msg):
        await asyncio.sleep(0.01)
        return {"id": msg["id"]}

    responder = RedisResponder(r_server, "test.inbox", handler)
    await responder.start()
    rpc = RedisRequestClient(r_client)
    await rpc.start()

    results = await asyncio.gather(
        rpc.call("test.inbox", {"id": 1}),
        rpc.call("test.inbox", {"id": 2}),
        rpc.call("test.inbox", {"id": 3}),
    )
    ids = {r["id"] for r in results}
    assert ids == {1, 2, 3}

    await rpc.stop()
    await responder.stop()


@pytest.mark.asyncio
async def test_timeout_when_nobody_listening():
    server = fakeredis.FakeServer()
    r = fakeredis.FakeRedis(server=server, decode_responses=True)
    rpc = RedisRequestClient(r, timeout=0.1)
    await rpc.start()

    with pytest.raises(asyncio.TimeoutError):
        await rpc.call("nobody.listening", {"x": 1})

    await rpc.stop()


@pytest.mark.asyncio
async def test_handler_exception_produces_error_reply(redis_pair):
    r_client, r_server, _ = redis_pair

    async def bad_handler(msg):
        raise ValueError("boom")

    responder = RedisResponder(r_server, "test.inbox", bad_handler)
    await responder.start()
    rpc = RedisRequestClient(r_client)
    await rpc.start()

    result = await rpc.call("test.inbox", {"x": 1})
    assert "error" in result

    await rpc.stop()
    await responder.stop()


@pytest.mark.asyncio
async def test_multiple_responders_independent(redis_pair):
    r_client, r_server, _ = redis_pair

    async def handler_a(msg):
        return {"from": "a"}

    async def handler_b(msg):
        return {"from": "b"}

    ra = RedisResponder(r_server, "inbox.a", handler_a)
    rb = RedisResponder(r_server, "inbox.b", handler_b)
    await ra.start()
    await rb.start()

    rpc = RedisRequestClient(r_client)
    await rpc.start()

    res_a = await rpc.call("inbox.a", {})
    res_b = await rpc.call("inbox.b", {})
    assert res_a["from"] == "a"
    assert res_b["from"] == "b"

    await rpc.stop()
    await ra.stop()
    await rb.stop()

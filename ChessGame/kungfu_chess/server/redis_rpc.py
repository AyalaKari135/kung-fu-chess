"""
Generic Redis request/response layer.

RedisRequestClient  — sends a request to a channel and waits for a reply.
RedisResponder      — listens on a channel, calls a handler, publishes the reply.

Both use a correlation_id so concurrent calls don't cross-deliver.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from typing import Callable, Awaitable


class RedisRequestClient:
    def __init__(self, redis_client, timeout: float = 5.0) -> None:
        self._r = redis_client
        self._timeout = timeout
        self._pending: dict[str, asyncio.Future] = {}
        self._reply_channel = f"rpc.replies.{uuid.uuid4().hex}"
        self._listener_task: asyncio.Task | None = None

    async def start(self) -> None:
        self._pubsub = self._r.pubsub()
        await asyncio.get_event_loop().run_in_executor(
            None, self._pubsub.subscribe, self._reply_channel
        )
        self._listener_task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._listener_task:
            self._listener_task.cancel()
        await asyncio.get_event_loop().run_in_executor(
            None, self._pubsub.close
        )

    async def call(self, channel: str, payload: dict) -> dict:
        cid = uuid.uuid4().hex
        future: asyncio.Future = asyncio.get_event_loop().create_future()
        self._pending[cid] = future
        payload = {**payload, "correlation_id": cid, "reply_to": self._reply_channel}
        await asyncio.get_event_loop().run_in_executor(
            None, self._r.publish, channel, json.dumps(payload)
        )
        try:
            return await asyncio.wait_for(asyncio.shield(future), self._timeout)
        except asyncio.TimeoutError:
            self._pending.pop(cid, None)
            raise

    async def _listen(self) -> None:
        loop = asyncio.get_event_loop()
        while True:
            msg = await loop.run_in_executor(None, self._pubsub.get_message, True, 0.05)
            if msg and msg["type"] == "message":
                data = json.loads(msg["data"])
                cid = data.get("correlation_id")
                fut = self._pending.pop(cid, None)
                if fut and not fut.done():
                    fut.set_result(data)
            await asyncio.sleep(0)


class RedisResponder:
    def __init__(self, redis_client, channel: str,
                 handler: Callable[[dict], Awaitable[dict]]) -> None:
        self._r = redis_client
        self._channel = channel
        self._handler = handler
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self._pubsub = self._r.pubsub()
        await asyncio.get_event_loop().run_in_executor(
            None, self._pubsub.subscribe, self._channel
        )
        self._task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        await asyncio.get_event_loop().run_in_executor(
            None, self._pubsub.close
        )

    async def _listen(self) -> None:
        loop = asyncio.get_event_loop()
        while True:
            msg = await loop.run_in_executor(None, self._pubsub.get_message, True, 0.05)
            if msg and msg["type"] == "message":
                request = json.loads(msg["data"])
                reply_to = request.get("reply_to")
                cid = request.get("correlation_id")
                try:
                    result = await self._handler(request)
                except Exception as e:
                    result = {"error": str(e)}
                if reply_to:
                    result = {**result, "correlation_id": cid}
                    await loop.run_in_executor(
                        None, self._r.publish, reply_to, json.dumps(result)
                    )
            await asyncio.sleep(0)

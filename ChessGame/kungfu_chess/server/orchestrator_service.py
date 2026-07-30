"""
OrchestratorNode — matchmaking, room management, shard assignment.

Listens on  orchestrator.inbox  for:
  play        {username, rating}  → waits for opponent, then starts game on a shard
  cancel_play {username}
  create_room {username, rating}  → returns room_id
  join_room   {username, rating, room_id}  → starts game on a shard when room is full

Publishes to  orchestrator.events  for gateway notifications:
  matched     {game_id, shard_id, white, black, white_rating, black_rating}
  room_created {room_id, username}
  room_joined  {game_id, shard_id, room_id, white, black, white_rating, black_rating}
  room_error   {room_id, reason}
  no_match     {username}
"""
from __future__ import annotations

import asyncio
import logging
import random
import uuid

from kungfu_chess.server.matchmaking.matchmaker import Matchmaker
from kungfu_chess.server.redis_rpc import RedisResponder, RedisRequestClient
from kungfu_chess.server.shard_registry import ShardRegistry, InMemoryShardRegistry

log = logging.getLogger("orchestrator")

MATCH_TIMEOUT = 60
ELO_WINDOW = 100


class OrchestratorNode:
    def __init__(self, redis_client,
                 shard_registry: ShardRegistry | None = None,
                 shard_count: int = 2) -> None:
        self._r = redis_client
        self._registry = shard_registry or InMemoryShardRegistry(shard_count)
        self._shard_count = shard_count
        self._matchmaker = Matchmaker()
        self._rooms: dict[str, dict] = {}          # room_id → {white, white_rating, event}
        self._waiting: dict[str, asyncio.Future] = {}  # username → future
        self._responder: RedisResponder | None = None
        self._rpc: RedisRequestClient | None = None
        self._tick_task: asyncio.Task | None = None

    async def start(self) -> None:
        self._rpc = RedisRequestClient(self._r)
        await self._rpc.start()
        self._responder = RedisResponder(self._r, "orchestrator.inbox", self._handle)
        await self._responder.start()
        self._tick_task = asyncio.create_task(self._matchmaking_tick())
        log.info("OrchestratorNode listening on orchestrator.inbox")

    async def stop(self) -> None:
        if self._tick_task:
            self._tick_task.cancel()
        if self._responder:
            await self._responder.stop()
        if self._rpc:
            await self._rpc.stop()

    def _publish(self, event: dict) -> None:
        import json
        self._r.publish("orchestrator.events", __import__("json").dumps(event))

    async def _handle(self, msg: dict) -> dict:
        action = msg.get("action")
        if action == "play":
            asyncio.create_task(self._handle_play(msg))
            return {"ok": True, "status": "queued"}
        if action == "cancel_play":
            self._matchmaker.remove_from_queue_by_username(msg.get("username", ""))
            return {"ok": True}
        if action == "create_room":
            return await self._handle_create_room(msg)
        if action == "join_room":
            asyncio.create_task(self._handle_join_room(msg))
            return {"ok": True, "status": "queued"}
        return {"error": f"unknown action: {action}"}

    async def _handle_play(self, msg: dict) -> None:
        username = msg["username"]
        rating = msg.get("rating", 1200)
        opponent = self._matchmaker.find_opponent(rating)
        if opponent:
            game_id = str(uuid.uuid4())
            shard_id = self._registry.assign(game_id)
            white, black = opponent["username"], username
            wr, br = opponent["rating"], rating
            await self._start_game_on_shard(shard_id, game_id, white, black, wr, br)
            self._publish({
                "type": "matched",
                "game_id": game_id, "shard_id": shard_id,
                "white": white, "black": black,
                "white_rating": wr, "black_rating": br,
            })
            # resolve the opponent's waiting future
            fut = self._waiting.pop(opponent["username"], None)
            if fut and not fut.done():
                fut.set_result({"game_id": game_id, "shard_id": shard_id,
                                "color": "w", "opponent": username})
        else:
            future: asyncio.Future = asyncio.get_event_loop().create_future()
            self._waiting[username] = future
            entry = {"username": username, "rating": rating,
                     "future": future, "ws": username}  # ws=username as key
            self._matchmaker.add_to_queue(entry)
            try:
                await asyncio.wait_for(future, timeout=MATCH_TIMEOUT)
            except asyncio.TimeoutError:
                self._matchmaker.remove_from_queue_by_username(username)
                self._waiting.pop(username, None)
                self._publish({"type": "no_match", "username": username})

    async def _handle_create_room(self, msg: dict) -> dict:
        room_id = self._new_room_id()
        self._rooms[room_id] = {
            "white": msg["username"],
            "white_rating": msg.get("rating", 1200),
            "ready": asyncio.Event(),
            "black": None,
            "black_rating": 1200,
        }
        self._publish({"type": "room_created", "room_id": room_id,
                       "username": msg["username"]})
        log.info(f"{msg['username']} created room {room_id}")
        return {"ok": True, "room_id": room_id}

    async def _handle_join_room(self, msg: dict) -> None:
        room_id = msg.get("room_id", "")
        room = self._rooms.get(room_id)
        if room is None:
            self._publish({"type": "room_error", "room_id": room_id,
                           "username": msg["username"], "reason": "Room not found"})
            return

        room["black"] = msg["username"]
        room["black_rating"] = msg.get("rating", 1200)

        game_id = str(uuid.uuid4())
        shard_id = self._registry.assign(game_id)
        white, black = room["white"], room["black"]
        wr, br = room["white_rating"], room["black_rating"]

        await self._start_game_on_shard(shard_id, game_id, white, black, wr, br)
        self._publish({
            "type": "room_joined",
            "game_id": game_id, "shard_id": shard_id, "room_id": room_id,
            "white": white, "black": black,
            "white_rating": wr, "black_rating": br,
        })
        log.info(f"{msg['username']} joined room {room_id}, game {game_id} on shard {shard_id}")

    async def _start_game_on_shard(self, shard_id: int, game_id: str,
                                    white: str, black: str,
                                    white_rating: int, black_rating: int) -> None:
        channel = f"shard.{shard_id}.inbox"
        await self._rpc.call(channel, {
            "action": "start_game",
            "game_id": game_id,
            "white": white, "black": black,
            "white_rating": white_rating, "black_rating": black_rating,
        })

    async def _matchmaking_tick(self) -> None:
        """Periodically expire stale queue entries (handled by wait_for timeout above)."""
        while True:
            await asyncio.sleep(5)

    def _new_room_id(self) -> str:
        while True:
            rid = str(random.randint(1000, 9999))
            if rid not in self._rooms:
                return rid

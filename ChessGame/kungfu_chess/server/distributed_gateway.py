"""
DistributedGateway — bridges WebSocket clients to the distributed backend.

Every game-affecting call becomes a Redis round trip via RedisRequestClient.
Domain events arrive from  game.{game_id}.events  (psubscribe once at startup).
Orchestrator notifications arrive from  orchestrator.events.

Ordering guarantee: ROOM_JOINED is sent to the joining player before game_started
is relayed, using a per-connection asyncio.Event gate (_pending_game_start_ack).
"""
from __future__ import annotations

import asyncio
import json
import logging

import websockets
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Request, Response
from websockets.datastructures import Headers

from kungfu_chess.server.auth.auth_service import login_or_register
from kungfu_chess.server.network.protocol import (
    CMD_LOGIN, CMD_PLAY, CMD_CREATE_ROOM, CMD_JOIN_ROOM, CMD_STEP, CMD_JUMP,
    MSG_LOGIN_OK, MSG_LOGIN_FAIL, MSG_WAITING, MSG_NO_MATCH,
    MSG_ROOM_CREATED, MSG_ROOM_JOINED, MSG_ROOM_ERROR,
    MSG_YOUR_COLOR, MSG_START, MSG_STEP, MSG_JUMP, MSG_REJECTED, MSG_GAME_OVER,
    cell_from_str,
)
from kungfu_chess.server.redis_rpc import RedisRequestClient
from kungfu_chess.server.shard_registry import ShardRegistry, InMemoryShardRegistry

log = logging.getLogger("gateway")

MATCH_TIMEOUT = 65  # slightly longer than orchestrator's 60s


class DistributedGateway:
    def __init__(self, redis_client,
                 shard_registry: ShardRegistry | None = None) -> None:
        self._r = redis_client
        self._registry = shard_registry or InMemoryShardRegistry()
        # username → websocket
        self._connections: dict[str, object] = {}
        # game_id → set of usernames in that game
        self._game_players: dict[str, set[str]] = {}
        # username → game_id
        self._player_game: dict[str, str] = {}
        # username → asyncio.Event (gate before relaying game_started)
        self._pending_game_start_ack: dict[str, asyncio.Event] = {}
        self._rpc: RedisRequestClient | None = None
        self._event_task: asyncio.Task | None = None
        self._orch_task: asyncio.Task | None = None
        self._player_colors: dict[tuple, str] = {}  # (game_id, username) → "w"|"b"
        self.active_connections: int = 0
        self.requests_total: int = 0

    async def start(self) -> None:
        self._rpc = RedisRequestClient(self._r)
        await self._rpc.start()

        # Subscribe to ALL game events once at startup (not per-game)
        self._event_pubsub = self._r.pubsub()
        await asyncio.get_event_loop().run_in_executor(
            None, self._event_pubsub.psubscribe, "game.*.events"
        )
        self._event_task = asyncio.create_task(self._relay_game_events())

        self._orch_pubsub = self._r.pubsub()
        await asyncio.get_event_loop().run_in_executor(
            None, self._orch_pubsub.subscribe, "orchestrator.events"
        )
        self._orch_task = asyncio.create_task(self._relay_orch_events())
        log.info("DistributedGateway started")

    async def stop(self) -> None:
        for task in (self._event_task, self._orch_task):
            if task:
                task.cancel()
        if self._rpc:
            await self._rpc.stop()

    # ── WebSocket handler ────────────────────────────────────────────────────

    def process_request(self, connection, request: Request) -> Response | None:
        """Intercept plain HTTP requests — serve /health, pass through WS upgrades."""
        if request.path == "/health":
            body = json.dumps({
                "status": "ok",
                "active_connections": self.active_connections,
                "requests_total": self.requests_total,
            }).encode()
            return Response(
                status_code=200,
                reason_phrase="OK",
                headers=Headers([
                    ("Content-Type", "application/json"),
                    ("Content-Length", str(len(body))),
                ]),
                body=body,
            )
        return None  # proceed with WebSocket handshake

    async def handle_client(self, ws) -> None:
        self.active_connections += 1
        username = await self._login(ws)
        if username is None:
            self.active_connections -= 1
            return
        self._connections[username] = ws
        try:
            await self._dispatch(ws, username)
        finally:
            self.active_connections -= 1
            self._connections.pop(username, None)
            game_id = self._player_game.pop(username, None)
            if game_id:
                shard_id = self._registry.get(game_id)
                if shard_id is not None:
                    asyncio.create_task(self._rpc.call(
                        f"shard.{shard_id}.inbox",
                        {"action": "forfeit", "game_id": game_id, "color": self._color_of(game_id, username)}
                    ))
                players = self._game_players.get(game_id, set())
                players.discard(username)

    async def _login(self, ws) -> str | None:
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=30)
            msg = json.loads(raw)
        except Exception:
            await ws.close()
            return None

        if msg.get("type") != CMD_LOGIN:
            await ws.send(json.dumps({"type": "error", "msg": "Expected login first"}))
            await ws.close()
            return None

        username = msg.get("username", "").strip()
        password = msg.get("password", "").strip()
        if not username or not password:
            await ws.send(json.dumps({"type": MSG_LOGIN_FAIL, "reason": "Missing credentials"}))
            await ws.close()
            return None

        result = login_or_register(username, password)
        if not result["ok"]:
            await ws.send(json.dumps({"type": MSG_LOGIN_FAIL, "reason": "Wrong password"}))
            await ws.close()
            return None

        await ws.send(json.dumps({"type": MSG_LOGIN_OK, "rating": result["rating"],
                                   "registered": result["registered"]}))
        log.info(f"[+] {username} logged in")
        return username

    async def _dispatch(self, ws, username: str) -> None:
        self.requests_total += 1
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=300)
            msg = json.loads(raw)
        except Exception:
            return

        action = msg.get("type")

        if action == CMD_PLAY:
            await self._handle_play(ws, username, msg)
        elif action == CMD_CREATE_ROOM:
            await self._handle_create_room(ws, username, msg)
        elif action == CMD_JOIN_ROOM:
            await self._handle_join_room(ws, username, msg)
        else:
            await ws.close()
            return

        # After game starts, relay in-game messages
        await self._relay_ingame(ws, username)

    async def _handle_play(self, ws, username: str, msg: dict) -> None:
        rating = msg.get("rating", 1200)
        gate = asyncio.Event()
        self._pending_game_start_ack[username] = gate
        await ws.send(json.dumps({"type": MSG_WAITING, "msg": "Looking for opponent..."}))
        try:
            await asyncio.wait_for(
                self._rpc.call("orchestrator.inbox", {
                    "action": "play", "username": username, "rating": rating
                }),
                timeout=MATCH_TIMEOUT,
            )
        except asyncio.TimeoutError:
            self._pending_game_start_ack.pop(username, None)
            await ws.send(json.dumps({"type": MSG_NO_MATCH,
                                      "msg": "Could not find an opponent."}))

    async def _handle_create_room(self, ws, username: str, msg: dict) -> None:
        rating = msg.get("rating", 1200)
        gate = asyncio.Event()
        self._pending_game_start_ack[username] = gate
        result = await self._rpc.call("orchestrator.inbox", {
            "action": "create_room", "username": username, "rating": rating
        })
        room_id = result.get("room_id", "")
        await ws.send(json.dumps({"type": MSG_ROOM_CREATED, "room_id": room_id}))

    async def _handle_join_room(self, ws, username: str, msg: dict) -> None:
        rating = msg.get("rating", 1200)
        room_id = str(msg.get("room_id", "")).strip()
        gate = asyncio.Event()
        self._pending_game_start_ack[username] = gate
        await self._rpc.call("orchestrator.inbox", {
            "action": "join_room", "username": username,
            "rating": rating, "room_id": room_id,
        })

    async def _relay_ingame(self, ws, username: str) -> None:
        """Forward CMD_STEP / CMD_JUMP from client to the correct shard."""
        try:
            async for raw in ws:
                msg = json.loads(raw)
                game_id = self._player_game.get(username)
                if game_id is None:
                    continue
                shard_id = self._registry.get(game_id)
                if shard_id is None:
                    continue
                color = self._color_of(game_id, username)
                if msg.get("type") == CMD_STEP:
                    await self._rpc.call(f"shard.{shard_id}.inbox", {
                        "action": "move_request", "game_id": game_id, "color": color,
                        "from": msg.get("from"), "to": msg.get("to"),
                        "piece_id": msg.get("piece_id", ""),
                        "final_dest": msg.get("final_dest", msg.get("to", "")),
                    })
                elif msg.get("type") == CMD_JUMP:
                    await self._rpc.call(f"shard.{shard_id}.inbox", {
                        "action": "jump_request", "game_id": game_id,
                        "color": color, "pos": msg.get("pos", ""),
                    })
        except ConnectionClosed:
            pass

    # ── Event relay ──────────────────────────────────────────────────────────

    async def _relay_game_events(self) -> None:
        loop = asyncio.get_event_loop()
        while True:
            msg = await loop.run_in_executor(
                None, self._event_pubsub.get_message, True, 0.05
            )
            if msg and msg["type"] == "pmessage":
                try:
                    event = json.loads(msg["data"])
                    await self._dispatch_game_event(event)
                except Exception as e:
                    log.warning(f"relay error: {e}")
            await asyncio.sleep(0)

    async def _relay_orch_events(self) -> None:
        loop = asyncio.get_event_loop()
        while True:
            msg = await loop.run_in_executor(
                None, self._orch_pubsub.get_message, True, 0.05
            )
            if msg and msg["type"] == "message":
                try:
                    event = json.loads(msg["data"])
                    await self._dispatch_orch_event(event)
                except Exception as e:
                    log.warning(f"orch relay error: {e}")
            await asyncio.sleep(0)

    async def _dispatch_game_event(self, event: dict) -> None:
        game_id = event.get("game_id")
        if not game_id:
            return

        # Wait up to 0.5s for _dispatch_orch_event to register the players
        for _ in range(10):
            if game_id in self._game_players:
                break
            await asyncio.sleep(0.05)

        players = self._game_players.get(game_id, set())
        event_type = event.get("type")

        if event_type == MSG_START:
            for username in list(players):
                gate = self._pending_game_start_ack.get(username)
                if gate:
                    # wait up to 1s for the gate to be set by _dispatch_orch_event
                    try:
                        await asyncio.wait_for(gate.wait(), timeout=1.0)
                    except asyncio.TimeoutError:
                        pass
                    self._pending_game_start_ack.pop(username, None)
                ws = self._connections.get(username)
                if ws:
                    color = self._color_of(game_id, username)
                    try:
                        await ws.send(json.dumps({"type": MSG_YOUR_COLOR, "color": color}))
                        await ws.send(json.dumps({
                            "type": MSG_START,
                            "black": event.get("black"),
                            "white": event.get("white"),
                            "color_w_rating": event.get("white_rating", 1200),
                            "color_b_rating": event.get("black_rating", 1200),
                        }))
                    except Exception:
                        pass
            return

        # All other events: relay as-is (strip game_id for client compat)
        out = {k: v for k, v in event.items() if k != "game_id"}
        for username in list(players):
            ws = self._connections.get(username)
            if ws:
                try:
                    await ws.send(json.dumps(out))
                except Exception:
                    pass

    async def _dispatch_orch_event(self, event: dict) -> None:
        etype = event.get("type")

        if etype == "matched":
            game_id = event["game_id"]
            shard_id = event["shard_id"]
            white, black = event["white"], event["black"]
            self._game_players[game_id] = {white, black}
            self._player_game[white] = game_id
            self._player_game[black] = game_id
            self._register_colors(game_id, white, black)
            # Release gates so game_started relay can proceed
            for u in (white, black):
                gate = self._pending_game_start_ack.get(u)
                if gate:
                    gate.set()

        elif etype == "room_created":
            pass  # already sent MSG_ROOM_CREATED in _handle_create_room

        elif etype == "room_joined":
            game_id = event["game_id"]
            shard_id = event["shard_id"]
            room_id = event["room_id"]
            white, black = event["white"], event["black"]
            self._game_players[game_id] = {white, black}
            self._player_game[white] = game_id
            self._player_game[black] = game_id
            self._register_colors(game_id, white, black)
            ws_black = self._connections.get(black)
            if ws_black:
                try:
                    await ws_black.send(json.dumps({
                        "type": MSG_ROOM_JOINED,
                        "room_id": room_id, "color": "b",
                    }))
                except Exception:
                    pass
            # Now release the gate
            for u in (white, black):
                gate = self._pending_game_start_ack.get(u)
                if gate:
                    gate.set()

        elif etype == "room_error":
            username = event.get("username")
            ws = self._connections.get(username)
            if ws:
                try:
                    await ws.send(json.dumps({
                        "type": MSG_ROOM_ERROR, "reason": event.get("reason", "error")
                    }))
                except Exception:
                    pass

        elif etype == "no_match":
            username = event.get("username")
            ws = self._connections.get(username)
            if ws:
                try:
                    await ws.send(json.dumps({"type": MSG_NO_MATCH,
                                              "msg": "Could not find an opponent."}))
                except Exception:
                    pass

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _color_of(self, game_id: str, username: str) -> str:
        return self._player_colors.get((game_id, username), "w")

    def _register_colors(self, game_id: str, white: str, black: str) -> None:
        self._player_colors[(game_id, white)] = "w"
        self._player_colors[(game_id, black)] = "b"

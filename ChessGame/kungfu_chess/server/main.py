import asyncio
import json
import logging
import random
import time
import uuid

import websockets

from kungfu_chess.server.auth.auth_service import login_or_register
from kungfu_chess.server.session.room import Room
from kungfu_chess.server.session.game_handler import run_game, run_viewer, end_game
from kungfu_chess.server.matchmaking.matchmaker import Matchmaker
from kungfu_chess.server.network.protocol import (
    CMD_LOGIN, CMD_PLAY, CMD_CREATE_ROOM, CMD_JOIN_ROOM,
    MSG_LOGIN_OK, MSG_LOGIN_FAIL, MSG_WAITING, MSG_NO_MATCH,
    MSG_ROOM_CREATED, MSG_ROOM_JOINED, MSG_ROOM_ERROR
)
from kungfu_chess.server.shard_registry import InMemoryShardRegistry

PORT = 8765
MATCH_TIMEOUT = 60

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("server.log", encoding="utf-8"),
        logging.StreamHandler(),
    ]
)
log = logging.getLogger("server")

_matchmaker = Matchmaker()
_rooms: dict[str, Room] = {}
_shard_registry = InMemoryShardRegistry()


def _new_room_id() -> str:
    while True:
        rid = str(random.randint(1000, 9999))
        if rid not in _rooms:
            return rid


def _start_game(game_id: str) -> int:
    """Assign a shard for game_id. Inert today (single process), load-bearing in Phase 4."""
    return _shard_registry.assign(game_id)


def shard_for(game_id: str) -> int | None:
    """Expose the shard assignment — used by tests and future observability."""
    return _shard_registry.get(game_id)


async def handle_client(ws) -> None:
    # ── Login ────────────────────────────────────────────────────────
    try:
        raw = await asyncio.wait_for(ws.recv(), timeout=30)
        msg = json.loads(raw)
    except Exception:
        await ws.close()
        return

    if msg.get("type") != CMD_LOGIN:
        await ws.send(json.dumps({"type": "error", "msg": "Expected login first"}))
        await ws.close()
        return

    username = msg.get("username", "").strip()
    password = msg.get("password", "").strip()
    if not username or not password:
        await ws.send(json.dumps({"type": MSG_LOGIN_FAIL, "reason": "Missing credentials"}))
        await ws.close()
        return

    result = login_or_register(username, password)
    if not result["ok"]:
        await ws.send(json.dumps({"type": MSG_LOGIN_FAIL, "reason": "Wrong password"}))
        await ws.close()
        return

    rating = result["rating"]
    await ws.send(json.dumps({"type": MSG_LOGIN_OK, "rating": rating,
                               "registered": result["registered"]}))
    log.info(f"[+] {username} logged in (rating: {rating})")

    # ── Wait for action ──────────────────────────────────────────────
    try:
        raw = await asyncio.wait_for(ws.recv(), timeout=300)
        msg = json.loads(raw)
    except Exception:
        await ws.close()
        return

    action = msg.get("type")

    if action == CMD_PLAY:
        await _handle_matchmaking(ws, username, rating)

    elif action == CMD_CREATE_ROOM:
        await _handle_create_room(ws, username, rating)

    elif action == CMD_JOIN_ROOM:
        await _handle_join_room(ws, username, rating, str(msg.get("room_id", "")).strip())

    else:
        await ws.close()


async def _handle_matchmaking(ws, username: str, rating: int) -> None:
    opponent = _matchmaker.find_opponent(rating)
    if opponent:
        game_id = str(uuid.uuid4())
        _start_game(game_id)
        room = Room()
        room.add_player(opponent["ws"], opponent["username"], opponent["rating"])
        room.add_player(ws, username, rating)
        opponent["room_future"].set_result(room)
        await run_game(ws, "b", room)
    else:
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        entry = {"ws": ws, "username": username, "rating": rating,
                 "joined_at": time.time(), "room_future": future}
        _matchmaker.add_to_queue(entry)
        await ws.send(json.dumps({"type": MSG_WAITING, "msg": "Looking for opponent..."}))
        try:
            room = await asyncio.wait_for(future, timeout=MATCH_TIMEOUT)
            await run_game(ws, "w", room)  # shard assigned by the opponent's branch
        except asyncio.TimeoutError:
            _matchmaker.remove_from_queue(ws)
            log.info(f"{username} — no match found after {MATCH_TIMEOUT}s")
            await ws.send(json.dumps({"type": MSG_NO_MATCH,
                                      "msg": "Could not find an opponent. Please try again."}))
        except Exception:
            pass


async def _handle_create_room(ws, username: str, rating: int) -> None:
    room_id = _new_room_id()
    _start_game(room_id)
    room = Room()
    room.add_player(ws, username, rating)
    _rooms[room_id] = room
    log.info(f"{username} created room {room_id}")
    await ws.send(json.dumps({"type": MSG_ROOM_CREATED, "room_id": room_id}))
    try:
        await asyncio.wait_for(_wait_for_room_ready(room), timeout=MATCH_TIMEOUT * 2)
        await run_game(ws, "w", room)
    except asyncio.TimeoutError:
        _rooms.pop(room_id, None)
        await ws.send(json.dumps({"type": MSG_NO_MATCH, "msg": "No one joined the room."}))


async def _handle_join_room(ws, username: str, rating: int, room_id: str) -> None:
    room = _rooms.get(room_id)
    if room is None:
        await ws.send(json.dumps({"type": MSG_ROOM_ERROR, "reason": "Room not found"}))
        await ws.close()
        return
    color = room.add_player(ws, username, rating)
    if color is not None:
        log.info(f"{username} joined room {room_id} as {color}")
        await ws.send(json.dumps({"type": MSG_ROOM_JOINED, "room_id": room_id, "color": color}))
        await run_game(ws, color, room)
    else:
        room.add_viewer(ws)
        log.info(f"{username} joined room {room_id} as viewer")
        await ws.send(json.dumps({"type": MSG_ROOM_JOINED, "room_id": room_id, "color": "viewer"}))
        await run_viewer(ws, room)


async def _wait_for_room_ready(room: Room) -> None:
    while not room.is_ready():
        await asyncio.sleep(0.5)


async def main() -> None:
    log.info(f"KungFu Chess server running on ws://localhost:{PORT}")
    print(f"KungFu Chess server running on ws://localhost:{PORT}")
    async with websockets.serve(handle_client, "localhost", PORT):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())

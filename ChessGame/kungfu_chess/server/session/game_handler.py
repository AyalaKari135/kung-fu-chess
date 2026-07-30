import asyncio
import json
import logging

import websockets

from kungfu_chess.model.position import Position
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.server.auth.auth_service import update_ratings
from kungfu_chess.server.session.room import Room
from kungfu_chess.server.session.disconnect_monitor import run_disconnect_monitor
from kungfu_chess.server.network.protocol import (
    CMD_STEP, CMD_JUMP, MSG_YOUR_COLOR, MSG_START, MSG_STEP, MSG_JUMP,
    MSG_REJECTED, MSG_GAME_OVER, cell_from_str, pos_to_str
)

log = logging.getLogger("server")
_rule_engine = RuleEngine()


async def run_viewer(ws, room: Room) -> None:
    log.info("Viewer connected")
    try:
        await room.broadcast({
            "type": MSG_START,
            "black": room.usernames.get("b", "?"),
            "white": room.usernames.get("w", "?"),
            "color_w_rating": room.ratings.get("w", 1200),
            "color_b_rating": room.ratings.get("b", 1200),
        })
        async for _ in ws:
            pass
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        if ws in room.viewers:
            room.viewers.remove(ws)


async def run_game(ws, color: str, room: Room) -> None:
    log.info(f"Game started — w={room.usernames['w']} b={room.usernames['b']}")
    await room.players[color].send(json.dumps({"type": MSG_YOUR_COLOR, "color": color}))
    await room.broadcast({
        "type": MSG_START,
        "black": room.usernames["b"],
        "white": room.usernames["w"],
        "color_w_rating": room.ratings["w"],
        "color_b_rating": room.ratings["b"],
    })

    try:
        async for raw in ws:
            if room.game_over:
                break
            msg = json.loads(raw)

            if msg.get("type") == CMD_JUMP:
                await _handle_jump(ws, msg, color, room)
                continue

            if msg.get("type") == CMD_STEP:
                await _handle_step(ws, msg, color, room)

    except websockets.exceptions.ConnectionClosed:
        log.info(f"[{color}] disconnected")
    finally:
        room.remove_player(ws)
        if not room.game_over and room.players:
            room._resign_task = asyncio.create_task(
                run_disconnect_monitor(room, color, end_game)
            )


async def _handle_jump(ws, msg: dict, color: str, room: Room) -> None:
    pos = cell_from_str(msg.get("pos", ""))
    if pos is None:
        return
    piece = room.board.get_piece(Position(*pos))
    if piece is None or piece.color.value != color:
        return
    log.info(f"[{color}] jump {msg['pos']}")
    await room.broadcast({"type": MSG_JUMP, "pos": msg["pos"], "color": color})


async def _handle_step(ws, msg: dict, color: str, room: Room) -> None:
    src = cell_from_str(msg.get("from", ""))
    dst = cell_from_str(msg.get("to", ""))
    if src is None or dst is None:
        return

    src_pos, dst_pos = Position(*src), Position(*dst)
    sent_piece_id = msg.get("piece_id", "")
    piece = None
    if sent_piece_id:
        piece = next((p for p in room.board._cells.values()
                      if p.piece_id == sent_piece_id), None)
    if piece is None:
        piece = room.board.get_piece(src_pos)
    if piece is None or piece.color.value != color:
        log.warning(f"[{color}] rejected not_your_piece")
        await ws.send(json.dumps({"type": MSG_REJECTED, "reason": "not_your_piece",
                                  "piece_id": sent_piece_id}))
        return

    src_pos = piece.position
    validation = _rule_engine.validate_step(room.board, src_pos, dst_pos, piece)
    if not validation.is_valid:
        log.warning(f"[{color}] rejected {validation.reason}")
        await ws.send(json.dumps({"type": MSG_REJECTED, "reason": validation.reason,
                                  "piece_id": piece.piece_id}))
        return

    final_dest = msg.get("final_dest", msg["to"])
    final_cell = cell_from_str(final_dest)
    final_pos = Position(*final_cell) if final_cell else dst_pos
    log.info(f"[{color}] step {msg['from']}→{final_dest} piece={piece.piece_id}")
    room.apply_step(piece, final_pos)
    await room.broadcast({
        "type": MSG_STEP, "from": msg["from"], "to": msg["to"],
        "color": color, "piece_id": piece.piece_id, "final_dest": final_dest,
    })

    winner = room.king_captured()
    if winner:
        await end_game(room, winner)


async def end_game(room: Room, winner_color: str) -> None:
    if room.game_over:
        return
    room.game_over = True
    loser_color = "b" if winner_color == "w" else "w"
    winner_name = room.usernames.get(winner_color, "?")
    loser_name = room.usernames.get(loser_color, "?")
    new_rw, new_rl = update_ratings(winner_name, loser_name)
    await room.broadcast({
        "type": MSG_GAME_OVER,
        "winner": winner_color,
        "new_ratings": {winner_color: new_rw, loser_color: new_rl},
    })
    log.info(f"Game over. Winner: {winner_name} ({new_rw}), Loser: {loser_name} ({new_rl})")

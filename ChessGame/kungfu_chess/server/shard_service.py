"""
ShardNode — runs game logic for the games assigned to this shard.

Listens on  shard.{shard_id}.inbox  for:
  start_game   {game_id, white, black, white_rating, black_rating}
  move_request {game_id, color, from, to, piece_id, final_dest}
  jump_request {game_id, color, pos}
  forfeit      {game_id, color}

Publishes game events to  game.{game_id}.events  (picked up by DistributedGateway).
"""
from __future__ import annotations

import asyncio
import json
import logging

from kungfu_chess.io.board_io import BoardParser, STANDARD_STARTING_POSITION
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import PieceKind
from kungfu_chess.model.position import Position
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.server.auth.auth_service import update_ratings
from kungfu_chess.server.network.protocol import (
    MSG_START, MSG_STEP, MSG_JUMP, MSG_REJECTED, MSG_GAME_OVER,
    MSG_YOUR_COLOR, cell_from_str,
)
from kungfu_chess.server.redis_rpc import RedisResponder

log = logging.getLogger("shard")
_rule_engine = RuleEngine()


class _Game:
    """In-memory game state for one active game on this shard."""

    def __init__(self, game_id: str, white: str, black: str,
                 white_rating: int, black_rating: int) -> None:
        self.game_id = game_id
        self.usernames = {"w": white, "b": black}
        self.ratings = {"w": white_rating, "b": black_rating}
        self.board: Board = BoardParser().parse(STANDARD_STARTING_POSITION)
        self.game_over = False
        self.move_seq = 0

    def king_captured(self) -> str | None:
        kings = {p.color.value for p in self.board._cells.values()
                 if p.kind == PieceKind.KING}
        if "w" not in kings:
            return "b"
        if "b" not in kings:
            return "w"
        return None

    def apply_step(self, piece, dst: Position) -> None:
        if self.board.get_piece(dst):
            self.board.remove_piece(dst)
        self.board.move_piece(piece.position, dst)
        self.move_seq += 1


class ShardNode:
    def __init__(self, redis_client, shard_id: int) -> None:
        self._r = redis_client
        self._shard_id = shard_id
        self._games: dict[str, _Game] = {}
        self._inbox = f"shard.{shard_id}.inbox"
        self._responder: RedisResponder | None = None

    async def start(self) -> None:
        self._responder = RedisResponder(self._r, self._inbox, self._handle)
        await self._responder.start()
        log.info(f"ShardNode {self._shard_id} listening on {self._inbox}")

    async def stop(self) -> None:
        if self._responder:
            await self._responder.stop()

    def _publish(self, game_id: str, event: dict) -> None:
        channel = f"game.{game_id}.events"
        self._r.publish(channel, json.dumps(event))

    async def _handle(self, msg: dict) -> dict:
        action = msg.get("action")
        if action == "start_game":
            return await self._start_game(msg)
        if action == "move_request":
            return await self._move_request(msg)
        if action == "jump_request":
            return await self._jump_request(msg)
        if action == "forfeit":
            return await self._forfeit(msg)
        return {"error": f"unknown action: {action}"}

    async def _start_game(self, msg: dict) -> dict:
        gid = msg["game_id"]
        game = _Game(
            gid,
            msg["white"], msg["black"],
            msg.get("white_rating", 1200), msg.get("black_rating", 1200),
        )
        self._games[gid] = game
        self._publish(gid, {
            "type": MSG_START,
            "game_id": gid,
            "white": msg["white"],
            "black": msg["black"],
            "white_rating": msg.get("white_rating", 1200),
            "black_rating": msg.get("black_rating", 1200),
        })
        log.info(f"[shard {self._shard_id}] started game {gid}")
        return {"ok": True}

    async def _move_request(self, msg: dict) -> dict:
        gid = msg.get("game_id", "")
        game = self._games.get(gid)
        if game is None or game.game_over:
            return {"ok": False, "reason": "no_game"}

        color = msg.get("color", "")
        sent_piece_id = msg.get("piece_id", "")
        src = cell_from_str(msg.get("from", ""))
        dst = cell_from_str(msg.get("to", ""))
        if src is None or dst is None:
            return {"ok": False, "reason": "bad_coords"}

        src_pos, dst_pos = Position(*src), Position(*dst)
        piece = None
        if sent_piece_id:
            piece = next((p for p in game.board._cells.values()
                          if p.piece_id == sent_piece_id), None)
        if piece is None:
            piece = game.board.get_piece(src_pos)
        if piece is None or piece.color.value != color:
            self._publish(gid, {"type": MSG_REJECTED, "game_id": gid,
                                 "reason": "not_your_piece", "piece_id": sent_piece_id})
            return {"ok": False, "reason": "not_your_piece"}

        validation = _rule_engine.validate_step(game.board, piece.position, dst_pos, piece)
        if not validation.is_valid:
            self._publish(gid, {"type": MSG_REJECTED, "game_id": gid,
                                 "reason": validation.reason, "piece_id": piece.piece_id})
            return {"ok": False, "reason": validation.reason}

        final_dest = msg.get("final_dest", msg.get("to", ""))
        final_cell = cell_from_str(final_dest)
        final_pos = Position(*final_cell) if final_cell else dst_pos
        game.apply_step(piece, final_pos)

        self._publish(gid, {
            "type": MSG_STEP, "game_id": gid,
            "from": msg.get("from"), "to": msg.get("to"),
            "color": color, "piece_id": piece.piece_id,
            "final_dest": final_dest,
        })

        winner = game.king_captured()
        if winner:
            await self._end_game(game, winner)

        return {"ok": True}

    async def _jump_request(self, msg: dict) -> dict:
        gid = msg.get("game_id", "")
        game = self._games.get(gid)
        if game is None or game.game_over:
            return {"ok": False, "reason": "no_game"}

        color = msg.get("color", "")
        pos_str = msg.get("pos", "")
        pos = cell_from_str(pos_str)
        if pos is None:
            return {"ok": False, "reason": "bad_coords"}

        piece = game.board.get_piece(Position(*pos))
        if piece is None or piece.color.value != color:
            return {"ok": False, "reason": "not_your_piece"}

        self._publish(gid, {"type": MSG_JUMP, "game_id": gid,
                             "pos": pos_str, "color": color})
        return {"ok": True}

    async def _forfeit(self, msg: dict) -> dict:
        gid = msg.get("game_id", "")
        game = self._games.get(gid)
        if game is None or game.game_over:
            return {"ok": False, "reason": "no_game"}
        color = msg.get("color", "")
        winner = "b" if color == "w" else "w"
        await self._end_game(game, winner)
        return {"ok": True}

    async def _end_game(self, game: _Game, winner_color: str) -> None:
        if game.game_over:
            return
        game.game_over = True
        loser_color = "b" if winner_color == "w" else "w"
        new_rw, new_rl = update_ratings(
            game.usernames[winner_color], game.usernames[loser_color]
        )
        self._publish(game.game_id, {
            "type": MSG_GAME_OVER,
            "game_id": game.game_id,
            "winner": winner_color,
            "new_ratings": {winner_color: new_rw, loser_color: new_rl},
        })
        log.info(f"[shard {self._shard_id}] game {game.game_id} over, winner={winner_color}")

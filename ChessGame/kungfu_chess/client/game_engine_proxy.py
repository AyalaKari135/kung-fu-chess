from __future__ import annotations
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceState
from kungfu_chess.server.network.protocol import cell_from_str


class GameEngineProxy:
    def __init__(self, engine, net, sound_obs=None):
        self._engine = engine
        self._net = net
        self._sound_obs = sound_obs

    def process(self) -> None:
        self._engine._countdown = self._net.countdown
        while not self._net.recv_queue.empty():
            msg = self._net.recv_queue.get_nowait()
            self._dispatch(msg)

    def _dispatch(self, msg: dict) -> None:
        handlers = {
            "step":      self._on_step,
            "jump":      self._on_jump,
            "game_over": self._on_game_over,
            "rejected":  self._on_rejected,
        }
        handler = handlers.get(msg.get("type"))
        if handler:
            handler(msg)

    def _on_step(self, msg: dict) -> None:
        if msg.get("color") == self._net.color:
            return
        final_cell = cell_from_str(msg.get("final_dest", msg["to"]))
        if final_cell is None:
            return
        final = Position(*final_cell)
        piece_id = msg.get("piece_id", "")
        piece = next((p for p in self._engine.board._cells.values()
                      if p.piece_id == piece_id), None) if piece_id else None
        if piece is None:
            src_cell = cell_from_str(msg["from"])
            if src_cell:
                piece = self._engine.board.get_piece(Position(*src_cell))
        if piece is not None:
            if not any(m.piece.piece_id == piece.piece_id
                       for m in self._engine._arbiter._active_motions):
                self._engine._arbiter.start_motion(piece, piece.position, final)

    def _on_jump(self, msg: dict) -> None:
        if msg.get("color") == self._net.color:
            return
        cell = cell_from_str(msg["pos"])
        if cell is None:
            return
        piece = self._engine.board.get_piece(Position(*cell))
        if piece is not None:
            self._engine._arbiter.start_jump(piece, Position(*cell))

    def _on_game_over(self, msg: dict) -> None:
        self._engine._countdown = None
        self._engine.game_over = True
        winner = msg.get("winner", "")
        my_color = getattr(self._net, "color", "")
        if self._sound_obs:
            self._sound_obs.on_game_over(winner, my_color=my_color)
        my_new = msg.get("new_ratings", {}).get(my_color)
        opp_color = "b" if my_color == "w" else "w"
        opp_new = msg.get("new_ratings", {}).get(opp_color)
        if winner == my_color:
            print(f"You WON! New rating: {my_new} (opponent: {opp_new})")
        else:
            print(f"You lost. New rating: {my_new} (opponent: {opp_new})")

    def _on_rejected(self, msg: dict) -> None:
        piece_id = msg.get("piece_id")
        if piece_id:
            self._engine._arbiter.cancel_motion(piece_id)
            piece = next((p for p in self._engine.board._cells.values()
                          if p.piece_id == piece_id), None)
            if piece is not None:
                piece.state = PieceState.IDLE

from __future__ import annotations
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.model.position import Position
from kungfu_chess.client.ws_client import NetworkClient
from kungfu_chess.server.network.protocol import pos_to_str


class NetworkController:
    def __init__(self, board_mapper: BoardMapper, engine: GameEngine, net: NetworkClient):
        self._mapper = board_mapper
        self._engine = engine
        self._net = net
        self._selected: Position | None = None

    @property
    def selected_cell(self):
        return (self._selected.row, self._selected.col) if self._selected else None

    def click(self, logic_x: int, logic_y: int) -> None:
        if self._engine.game_over:
            return
        position = self._mapper.pixel_to_cell(logic_x, logic_y, self._engine.board)
        if position is None:
            self._selected = None
            return

        if self._selected is None:
            piece = self._engine.board.get_piece(position)
            if piece is not None and piece.color.value == self._net.color:
                self._selected = position
            return

        piece_at_dest = self._engine.board.get_piece(position)
        selected_piece = self._engine.board.get_piece(self._selected)

        if position == self._selected:
            result = self._engine.request_jump(position)
            if result.is_accepted:
                self._net.send_jump(pos_to_str(position.row, position.col))
            self._selected = None

        elif (piece_at_dest is not None and selected_piece is not None
              and piece_at_dest.color == selected_piece.color):
            self._selected = position

        else:
            result = self._engine.request_move(self._selected, position)
            if result.is_accepted:
                src = self._selected
                first = result.path[0]
                self._net.send_step(
                    pos_to_str(src.row, src.col),
                    pos_to_str(first.row, first.col),
                    selected_piece.piece_id,
                    pos_to_str(position.row, position.col),
                )
            self._selected = None

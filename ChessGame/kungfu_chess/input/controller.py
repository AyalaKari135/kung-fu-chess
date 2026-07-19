from __future__ import annotations
from typing import Optional
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.model.position import Position


# Translates user clicks into move commands. Manages selection state.
class Controller:
    def __init__(self, board_mapper: BoardMapper, game_engine):
        self._board_mapper = board_mapper
        self._game_engine = game_engine
        self._selected: Optional[Position] = None

    @property
    def selected_cell(self):
        if self._selected is None:
            return None
        return (self._selected.row, self._selected.col)

    # Handles a pixel click: selects a piece on first click, sends a move on second click.
    # Clicking a friendly piece while one is selected replaces the selection.
    # Clicking outside the board cancels the selection.
    def click(self, x: int, y: int) -> None:
        position = self._board_mapper.pixel_to_cell(x, y, self._game_engine.board)
        if position is None:
            self._selected = None
            return
        if self._selected is None:
            if not self._game_engine.board.is_empty(position):
                self._selected = position
        else:
            piece_at_dest = self._game_engine.board.get_piece(position)
            selected_piece = self._game_engine.board.get_piece(self._selected)
            if position == self._selected:
                self._game_engine.request_jump(position)
                self._selected = None
            elif (piece_at_dest is not None and selected_piece is not None
                    and piece_at_dest.color == selected_piece.color):
                self._selected = position
            else:
                self._game_engine.request_move(self._selected, position)
                self._selected = None

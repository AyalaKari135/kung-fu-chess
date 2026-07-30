from __future__ import annotations
from typing import Optional
from kungfu_chess.model.position import Position

CELL_SIZE = 100


class BoardMapper:
    def pixel_to_cell(self, x: int, y: int, board) -> Optional[Position]:
        row = y // CELL_SIZE
        col = x // CELL_SIZE
        position = Position(row, col)
        if not board.is_within_bounds(position):
            return None
        return position

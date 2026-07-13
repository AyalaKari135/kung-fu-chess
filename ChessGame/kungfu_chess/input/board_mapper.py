from __future__ import annotations
from typing import Optional
from kungfu_chess.model.position import Position

# Each cell is 100x100 pixels.
CELL_SIZE = 100


# Converts pixel coordinates to board cells. Keeps pixel knowledge out of the model.
class BoardMapper:

    # Returns the board Position for a pixel click, or None if outside the board.
    def pixel_to_cell(self, x: int, y: int, board) -> Optional[Position]:
        row = y // CELL_SIZE
        col = x // CELL_SIZE
        position = Position(row, col)
        if not board.is_within_bounds(position):
            return None
        return position

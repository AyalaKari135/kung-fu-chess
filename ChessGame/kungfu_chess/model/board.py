from __future__ import annotations
from typing import Dict, Optional
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece


# Stores the logical arrangement of pieces. Knows what exists — not what is legal.
class Board:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self._cells: Dict[Position, Piece] = {}

    # Returns True if the position is inside the board.
    def is_within_bounds(self, position: Position) -> bool:
        return 0 <= position.row < self.rows and 0 <= position.col < self.cols

    # Returns the piece at the cell, or None if empty.
    def get_piece(self, position: Position) -> Optional[Piece]:
        return self._cells.get(position)

    # Returns True if no piece occupies the cell.
    def is_empty(self, position: Position) -> bool:
        return position not in self._cells

    # Places a piece on the board. Raises ValueError if the cell is already occupied.
    def add_piece(self, piece: Piece) -> None:
        if not self.is_empty(piece.position):
            raise ValueError(f"Cell {piece.position} is already occupied")
        self._cells[piece.position] = piece

    # Removes the piece at the given cell.
    def remove_piece(self, position: Position) -> None:
        if position in self._cells:
            del self._cells[position]

    # Moves a piece from source to destination. Assumes the move is already validated.
    def move_piece(self, source: Position, destination: Position) -> None:
        piece = self._cells.pop(source)
        self._cells[destination] = piece
        piece.position = destination

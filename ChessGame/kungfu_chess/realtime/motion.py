from dataclasses import dataclass
from typing import List
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceKind

MS_PER_CELL = 400


def build_path(source: Position, destination: Position, kind: PieceKind) -> List[Position]:
    if kind == PieceKind.KNIGHT:
        return [destination]
    cells = []
    row, col = source.row, source.col
    dr = 0 if destination.row == row else (1 if destination.row > row else -1)
    dc = 0 if destination.col == col else (1 if destination.col > col else -1)
    row += dr
    col += dc
    while True:
        cells.append(Position(row, col))
        if row == destination.row and col == destination.col:
            break
        row += dr
        col += dc
    return cells


@dataclass
class Motion:
    piece: Piece
    source: Position
    destination: Position
    remaining_path: List[Position]
    elapsed_ms: int = 0
    start_time_ms: int = 0

    @property
    def duration_ms(self) -> int:
        """Total duration for the entire remaining path from current source."""
        total_cells = 1 + len(self.remaining_path)  # destination + remaining
        return MS_PER_CELL * total_cells

    def is_complete(self) -> bool:
        return self.elapsed_ms >= MS_PER_CELL

    def arrival_time_at(self, pos: Position) -> int:
        """Returns the absolute time (ms) when this motion passes through pos."""
        all_cells = [self.destination] + list(reversed(self.remaining_path))
        # rebuild full path from source: source → destination → remaining
        # remaining_path holds cells AFTER current destination
        # full sequence from source: destination is step 1, remaining_path are steps 2+
        full_path = [self.destination] + list(self.remaining_path)
        for i, cell in enumerate(full_path):
            if cell == pos:
                return self.start_time_ms + (i + 1) * MS_PER_CELL
        return self.start_time_ms

    def current_cell(self, current_time_ms: int):
        elapsed = current_time_ms - self.start_time_ms
        fraction = min(elapsed / MS_PER_CELL, 1.0)
        row = self.source.row + (self.destination.row - self.source.row) * fraction
        col = self.source.col + (self.destination.col - self.source.col) * fraction
        return type('Pos', (), {'row': row, 'col': col})()

    @staticmethod
    def create(piece: Piece, source: Position, destination: Position,
               start_time_ms: int = 0) -> 'Motion':
        path = build_path(source, destination, piece.kind)
        first_step = path[0]
        return Motion(piece, source, first_step, path[1:], 0, start_time_ms)

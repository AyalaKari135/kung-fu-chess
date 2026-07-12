from dataclasses import dataclass
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece

MS_PER_CELL = 1000

@dataclass
class Motion:
    piece: Piece
    source: Position
    destination: Position
    duration_ms: int
    elapsed_ms: int = 0

    @staticmethod
    def create(piece: Piece, source: Position, destination: Position) -> 'Motion':
        steps = max(abs(destination.row - source.row), abs(destination.col - source.col))
        return Motion(piece, source, destination, steps * MS_PER_CELL)

    def is_complete(self) -> bool:
        return self.elapsed_ms >= self.duration_ms

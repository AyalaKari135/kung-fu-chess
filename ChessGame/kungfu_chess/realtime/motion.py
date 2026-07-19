from dataclasses import dataclass, field
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece

# One cell of movement takes 200 ms. N cells take N * 200 ms.
MS_PER_CELL = 200


# Tracks a single active movement from source to destination over simulated time.
@dataclass
class Motion:
    piece: Piece
    source: Position
    destination: Position
    duration_ms: int
    elapsed_ms: int = 0
    start_time_ms: int = 0

    # Creates a Motion with duration based on Chebyshev cell distance.
    @staticmethod
    def create(piece: Piece, source: Position, destination: Position, start_time_ms: int = 0) -> 'Motion':
        steps = max(abs(destination.row - source.row), abs(destination.col - source.col))
        return Motion(piece, source, destination, steps * MS_PER_CELL, 0, start_time_ms)

    # Returns True when the piece has travelled long enough to arrive.
    def is_complete(self) -> bool:
        return self.elapsed_ms >= self.duration_ms

    # Returns the absolute game-time at which this piece arrives at a given position on its path.
    def arrival_time_at(self, pos: Position) -> int:
        steps = max(abs(pos.row - self.source.row), abs(pos.col - self.source.col))
        return self.start_time_ms + steps * MS_PER_CELL

    # Returns the interpolated float position of the piece at a given absolute game time.
    def current_cell(self, current_time_ms: int):
        elapsed = current_time_ms - self.start_time_ms
        steps = max(abs(self.destination.row - self.source.row),
                    abs(self.destination.col - self.source.col))
        if steps == 0:
            return self.destination
        fraction = min(elapsed / (steps * MS_PER_CELL), 1.0)
        row = self.source.row + (self.destination.row - self.source.row) * fraction
        col = self.source.col + (self.destination.col - self.source.col) * fraction
        return type('Pos', (), {'row': row, 'col': col})()

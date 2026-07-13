from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Tuple
from kungfu_chess.model.piece import PieceColor, PieceKind, PieceState


# Read-only snapshot of a single piece for the renderer.
@dataclass(frozen=True)
class PieceSnapshot:
    piece_id: str
    color: PieceColor
    kind: PieceKind
    row: int
    col: int
    state: PieceState


# Read-only snapshot of the full game state passed to the renderer.
@dataclass(frozen=True)
class GameSnapshot:
    board_rows: int
    board_cols: int
    pieces: tuple
    selected_cell: Optional[Tuple[int, int]]
    game_over: bool

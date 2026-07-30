from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Tuple
from kungfu_chess.model.piece import PieceColor, PieceKind, PieceState


@dataclass(frozen=True)
class PieceSnapshot:
    piece_id: str
    color: PieceColor
    kind: PieceKind
    row: int
    col: int
    state: PieceState
    visual_row: float = -1.0
    visual_col: float = -1.0
    rest_fraction: float = 0.0


@dataclass(frozen=True)
class GameSnapshot:
    board_rows: int
    board_cols: int
    pieces: tuple
    selected_cell: Optional[Tuple[int, int]]
    game_over: bool
    countdown: Optional[int] = None
    game_start_at: Optional[float] = None

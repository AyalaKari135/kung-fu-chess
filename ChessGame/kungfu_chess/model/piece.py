from enum import Enum
from kungfu_chess.model.position import Position


class PieceColor(Enum):
    WHITE = 'w'
    BLACK = 'b'


class PieceKind(Enum):
    KING = 'K'
    QUEEN = 'Q'
    ROOK = 'R'
    BISHOP = 'B'
    KNIGHT = 'N'
    PAWN = 'P'


# Lifecycle state of a piece: idle on board, moving, airborne (jump), or captured.
class PieceState(Enum):
    IDLE = 'idle'
    MOVING = 'moving'
    AIRBORNE = 'airborne'
    CAPTURED = 'captured'
    LONG_REST = 'long_rest'
    SHORT_REST = 'short_rest'


# A chess piece with stable identity, color, kind, position, and lifecycle state.
class Piece:
    def __init__(self, piece_id: str, color: PieceColor, kind: PieceKind, position: Position):
        self.piece_id = piece_id
        self.color = color
        self.kind = kind
        self.position = position
        self.state = PieceState.IDLE
        self.just_landed: bool = False  # True during SHORT_REST after a jump — untouchable

    # Returns the two-character board token, e.g. "wR" or "bK".
    def __repr__(self):
        return f"{self.color.value}{self.kind.value}"

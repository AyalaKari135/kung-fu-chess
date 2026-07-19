from dataclasses import dataclass
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceState
from kungfu_chess.rules.piece_rules import PIECE_RULES

# Result of a legality check. reason is "ok" or a stable rejection string.
@dataclass(frozen=True)
class MoveValidation:
    is_valid: bool
    reason: str

# Validates move legality against chess rules. Read-only — never mutates the board.
class RuleEngine:

    # Returns MoveValidation for moving from source to destination.
    def validate_move(self, board, source: Position, destination: Position) -> MoveValidation:
        if not board.is_within_bounds(source) or not board.is_within_bounds(destination):
            return MoveValidation(False, "outside_board")
        piece = board.get_piece(source)
        if piece is None:
            return MoveValidation(False, "empty_source")
        if piece.state != PieceState.IDLE:
            return MoveValidation(False, "piece_not_idle")
        occupant = board.get_piece(destination)
        if occupant is not None and occupant.color == piece.color:
            return MoveValidation(False, "friendly_destination")
        rule = PIECE_RULES.get(piece.kind)
        if destination not in rule.legal_destinations(board, piece):
            return MoveValidation(False, "illegal_piece_move")
        return MoveValidation(True, "ok")
    
    
    
    


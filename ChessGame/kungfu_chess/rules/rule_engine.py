from dataclasses import dataclass
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceState, PieceKind
from kungfu_chess.rules.piece_rules import PIECE_RULES


@dataclass(frozen=True)
class MoveValidation:
    is_valid: bool
    reason: str


class RuleEngine:

    def validate_move(self, board, source: Position, destination: Position) -> MoveValidation:
        if not board.is_within_bounds(source) or not board.is_within_bounds(destination):
            return MoveValidation(False, "outside_board")
        piece = board.get_piece(source)
        if piece is None:
            return MoveValidation(False, "empty_source")
        if piece.state != PieceState.IDLE and piece.state.value not in ("long_rest", "short_rest"):
            return MoveValidation(False, "piece_not_idle")
        occupant = board.get_piece(destination)
        if occupant is not None and occupant.color == piece.color and occupant.state == PieceState.IDLE:
            return MoveValidation(False, "friendly_destination")
        rule = PIECE_RULES.get(piece.kind)
        if destination not in rule.legal_destinations(board, piece):
            return MoveValidation(False, "illegal_piece_move")
        return MoveValidation(True, "ok")

    def validate_step(self, board, src: Position, dst: Position, piece) -> MoveValidation:
        dr = abs(dst.row - src.row)
        dc = abs(dst.col - src.col)
        if piece.kind == PieceKind.KNIGHT:
            if not ((dr == 2 and dc == 1) or (dr == 1 and dc == 2)):
                return MoveValidation(False, "invalid_step")
        elif max(dr, dc) != 1:
            return MoveValidation(False, "invalid_step")
        occupant = board.get_piece(dst)
        if occupant is not None and occupant.color == piece.color:
            return MoveValidation(False, "friendly_destination")
        return MoveValidation(True, "ok")

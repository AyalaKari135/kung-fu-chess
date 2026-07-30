from __future__ import annotations
from typing import Set, List, Tuple, Dict
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind


class PieceRule:
    def legal_destinations(self, board, piece: Piece) -> Set[Position]:
        raise NotImplementedError


class SlidingRule(PieceRule):
    def __init__(self, directions: List[Tuple[int, int]]):
        self.directions = directions

    def legal_destinations(self, board, piece: Piece) -> Set[Position]:
        from kungfu_chess.model.piece import PieceState
        destinations = set()
        for step_row, step_col in self.directions:
            curr = Position(piece.position.row + step_row, piece.position.col + step_col)
            while board.is_within_bounds(curr):
                occupant = board.get_piece(curr)
                if occupant is None:
                    destinations.add(curr)
                elif occupant.color != piece.color:
                    destinations.add(curr)
                    break
                elif occupant.state == PieceState.MOVING:
                    # moving friendly — treat as transparent (will leave before we arrive)
                    destinations.add(curr)
                else:
                    break
                curr = Position(curr.row + step_row, curr.col + step_col)
        return destinations


class RookRule(SlidingRule):
    def __init__(self):
        super().__init__([(1, 0), (-1, 0), (0, 1), (0, -1)])


class BishopRule(SlidingRule):
    def __init__(self):
        super().__init__([(1, 1), (1, -1), (-1, 1), (-1, -1)])


class QueenRule(SlidingRule):
    def __init__(self):
        super().__init__([(1, 0), (-1, 0), (0, 1), (0, -1),
                          (1, 1), (1, -1), (-1, 1), (-1, -1)])


class KnightRule(PieceRule):
    def legal_destinations(self, board, piece: Piece) -> Set[Position]:
        destinations = set()
        for delta_row, delta_col in [(2, 1), (2, -1), (-2, 1), (-2, -1),
                                     (1, 2), (1, -2), (-1, 2), (-1, -2)]:
            candidate = Position(piece.position.row + delta_row,
                                 piece.position.col + delta_col)
            if board.is_within_bounds(candidate):
                occupant = board.get_piece(candidate)
                if occupant is None or occupant.color != piece.color:
                    destinations.add(candidate)
        return destinations


class KingRule(PieceRule):
    def legal_destinations(self, board, piece: Piece) -> Set[Position]:
        destinations = set()
        for delta_row in [-1, 0, 1]:
            for delta_col in [-1, 0, 1]:
                if delta_row == 0 and delta_col == 0:
                    continue
                candidate = Position(piece.position.row + delta_row,
                                     piece.position.col + delta_col)
                if board.is_within_bounds(candidate):
                    occupant = board.get_piece(candidate)
                    if occupant is None or occupant.color != piece.color:
                        destinations.add(candidate)
        return destinations

class PawnRule(PieceRule):
    def legal_destinations(self, board, piece: Piece) -> Set[Position]:
        destinations = set()
        direction = -1 if piece.color == PieceColor.WHITE else 1
        start_row = board.rows - 2 if piece.color == PieceColor.WHITE else 1

        forward = Position(piece.position.row + direction, piece.position.col)
        if board.is_within_bounds(forward) and board.is_empty(forward):
            destinations.add(forward)
            if piece.position.row == start_row:
                double = Position(piece.position.row + 2 * direction, piece.position.col)
                if board.is_within_bounds(double) and board.is_empty(double):
                    destinations.add(double)

        for delta_col in [-1, 1]:
            diagonal = Position(piece.position.row + direction,
                                piece.position.col + delta_col)
            if board.is_within_bounds(diagonal):
                occupant = board.get_piece(diagonal)
                if occupant is not None and occupant.color != piece.color:
                    destinations.add(diagonal)

        return destinations

PIECE_RULES: Dict[PieceKind, PieceRule] = {
    PieceKind.ROOK: RookRule(),
    PieceKind.BISHOP: BishopRule(),
    PieceKind.QUEEN: QueenRule(),
    PieceKind.KNIGHT: KnightRule(),
    PieceKind.KING: KingRule(),
    PieceKind.PAWN: PawnRule(),
}

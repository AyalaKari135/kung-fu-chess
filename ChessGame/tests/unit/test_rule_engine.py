import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
from kungfu_chess.rules.rule_engine import RuleEngine


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))

def make_board_with(*pieces):
    max_row = max(p.position.row for p in pieces) + 1
    max_col = max(p.position.col for p in pieces) + 1
    board = Board(max(max_row, 3), max(max_col, 3))
    for piece in pieces:
        board.add_piece(piece)
    return board


class TestRuleEngine(unittest.TestCase):

    def test_valid_move(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        result = RuleEngine().validate_move(board, Position(0, 0), Position(0, 2))
        self.assertTrue(result.is_valid)
        self.assertEqual(result.reason, "ok")

    def test_outside_board(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        result = RuleEngine().validate_move(board, Position(0, 0), Position(0, 99))
        self.assertFalse(result.is_valid)
        self.assertEqual(result.reason, "outside_board")

    def test_empty_source(self):
        board = Board(3, 3)
        result = RuleEngine().validate_move(board, Position(0, 0), Position(0, 1))
        self.assertFalse(result.is_valid)
        self.assertEqual(result.reason, "empty_source")

    def test_friendly_destination(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        friendly = make_piece(PieceColor.WHITE, PieceKind.PAWN, 0, 1)
        board = make_board_with(rook, friendly)
        result = RuleEngine().validate_move(board, Position(0, 0), Position(0, 1))
        self.assertFalse(result.is_valid)
        self.assertEqual(result.reason, "friendly_destination")

    def test_illegal_piece_move(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        result = RuleEngine().validate_move(board, Position(0, 0), Position(1, 1))
        self.assertFalse(result.is_valid)
        self.assertEqual(result.reason, "illegal_piece_move")

    def test_rule_engine_does_not_mutate_board(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        RuleEngine().validate_move(board, Position(0, 0), Position(0, 2))
        self.assertIsNotNone(board.get_piece(Position(0, 0)))
        self.assertIsNone(board.get_piece(Position(0, 2)))


if __name__ == '__main__':
    unittest.main()

import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
from kungfu_chess.rules.piece_rules import RookRule, BishopRule, QueenRule, KnightRule, KingRule, PawnRule


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))


def make_board(*pieces, rows=5, cols=5):
    board = Board(rows, cols)
    for p in pieces:
        board.add_piece(p)
    return board


class TestRookRule(unittest.TestCase):

    def test_moves_horizontally_and_vertically(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 2, 2)
        board = make_board(rook)
        dests = RookRule().legal_destinations(board, rook)
        self.assertIn(Position(2, 0), dests)
        self.assertIn(Position(2, 4), dests)
        self.assertIn(Position(0, 2), dests)
        self.assertIn(Position(4, 2), dests)

    def test_does_not_move_diagonally(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board(rook)
        dests = RookRule().legal_destinations(board, rook)
        self.assertNotIn(Position(1, 1), dests)

    def test_blocked_by_friendly(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        friendly = make_piece(PieceColor.WHITE, PieceKind.PAWN, 0, 2)
        board = make_board(rook, friendly)
        dests = RookRule().legal_destinations(board, rook)
        self.assertIn(Position(0, 1), dests)
        self.assertNotIn(Position(0, 2), dests)
        self.assertNotIn(Position(0, 3), dests)

    def test_captures_enemy_but_not_past(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        enemy = make_piece(PieceColor.BLACK, PieceKind.PAWN, 0, 2)
        board = make_board(rook, enemy)
        dests = RookRule().legal_destinations(board, rook)
        self.assertIn(Position(0, 2), dests)
        self.assertNotIn(Position(0, 3), dests)


class TestBishopRule(unittest.TestCase):

    def test_moves_diagonally(self):
        bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 2, 2)
        board = make_board(bishop)
        dests = BishopRule().legal_destinations(board, bishop)
        self.assertIn(Position(0, 0), dests)
        self.assertIn(Position(4, 4), dests)
        self.assertIn(Position(0, 4), dests)
        self.assertIn(Position(4, 0), dests)

    def test_does_not_move_straight(self):
        bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 2, 2)
        board = make_board(bishop)
        dests = BishopRule().legal_destinations(board, bishop)
        self.assertNotIn(Position(2, 0), dests)
        self.assertNotIn(Position(0, 2), dests)

    def test_blocked_by_friendly(self):
        bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 0, 0)
        friendly = make_piece(PieceColor.WHITE, PieceKind.PAWN, 2, 2)
        board = make_board(bishop, friendly)
        dests = BishopRule().legal_destinations(board, bishop)
        self.assertIn(Position(1, 1), dests)
        self.assertNotIn(Position(2, 2), dests)

    def test_captures_enemy_but_not_past(self):
        bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 0, 0)
        enemy = make_piece(PieceColor.BLACK, PieceKind.PAWN, 2, 2)
        board = make_board(bishop, enemy)
        dests = BishopRule().legal_destinations(board, bishop)
        self.assertIn(Position(2, 2), dests)
        self.assertNotIn(Position(3, 3), dests)


class TestQueenRule(unittest.TestCase):

    def test_combines_rook_and_bishop(self):
        queen = make_piece(PieceColor.WHITE, PieceKind.QUEEN, 2, 2)
        board = make_board(queen)
        dests = QueenRule().legal_destinations(board, queen)
        # rook directions
        self.assertIn(Position(2, 0), dests)
        self.assertIn(Position(0, 2), dests)
        # bishop directions
        self.assertIn(Position(0, 0), dests)
        self.assertIn(Position(4, 4), dests)


class TestKnightRule(unittest.TestCase):

    def test_l_shaped_moves(self):
        knight = make_piece(PieceColor.WHITE, PieceKind.KNIGHT, 2, 2)
        board = make_board(knight)
        dests = KnightRule().legal_destinations(board, knight)
        self.assertIn(Position(0, 1), dests)
        self.assertIn(Position(0, 3), dests)
        self.assertIn(Position(4, 1), dests)
        self.assertIn(Position(4, 3), dests)
        self.assertIn(Position(1, 0), dests)
        self.assertIn(Position(3, 0), dests)
        self.assertIn(Position(1, 4), dests)
        self.assertIn(Position(3, 4), dests)

    def test_jumps_over_blockers(self):
        knight = make_piece(PieceColor.WHITE, PieceKind.KNIGHT, 0, 0)
        blocker = make_piece(PieceColor.WHITE, PieceKind.PAWN, 0, 1)
        blocker2 = make_piece(PieceColor.WHITE, PieceKind.PAWN, 1, 0)
        board = make_board(knight, blocker, blocker2)
        dests = KnightRule().legal_destinations(board, knight)
        self.assertIn(Position(2, 1), dests)
        self.assertIn(Position(1, 2), dests)

    def test_cannot_land_on_friendly(self):
        knight = make_piece(PieceColor.WHITE, PieceKind.KNIGHT, 0, 0)
        friendly = make_piece(PieceColor.WHITE, PieceKind.PAWN, 2, 1)
        board = make_board(knight, friendly)
        dests = KnightRule().legal_destinations(board, knight)
        self.assertNotIn(Position(2, 1), dests)


class TestKingRule(unittest.TestCase):

    def test_moves_one_cell_in_any_direction(self):
        king = make_piece(PieceColor.WHITE, PieceKind.KING, 2, 2)
        board = make_board(king)
        dests = KingRule().legal_destinations(board, king)
        expected = {
            Position(1, 1), Position(1, 2), Position(1, 3),
            Position(2, 1),                 Position(2, 3),
            Position(3, 1), Position(3, 2), Position(3, 3),
        }
        self.assertEqual(dests, expected)

    def test_cannot_move_two_cells(self):
        king = make_piece(PieceColor.WHITE, PieceKind.KING, 2, 2)
        board = make_board(king)
        dests = KingRule().legal_destinations(board, king)
        self.assertNotIn(Position(2, 4), dests)

    def test_cannot_land_on_friendly(self):
        king = make_piece(PieceColor.WHITE, PieceKind.KING, 2, 2)
        friendly = make_piece(PieceColor.WHITE, PieceKind.PAWN, 2, 3)
        board = make_board(king, friendly)
        dests = KingRule().legal_destinations(board, king)
        self.assertNotIn(Position(2, 3), dests)


class TestPawnRule(unittest.TestCase):

    def test_white_moves_up(self):
        pawn = make_piece(PieceColor.WHITE, PieceKind.PAWN, 3, 2)
        board = make_board(pawn)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertIn(Position(2, 2), dests)
        self.assertNotIn(Position(4, 2), dests)

    def test_black_moves_down(self):
        pawn = make_piece(PieceColor.BLACK, PieceKind.PAWN, 1, 2)
        board = make_board(pawn)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertIn(Position(2, 2), dests)
        self.assertNotIn(Position(0, 2), dests)

    def test_blocked_forward(self):
        pawn = make_piece(PieceColor.WHITE, PieceKind.PAWN, 3, 2)
        blocker = make_piece(PieceColor.BLACK, PieceKind.PAWN, 2, 2)
        board = make_board(pawn, blocker)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertNotIn(Position(2, 2), dests)

    def test_captures_diagonally(self):
        pawn = make_piece(PieceColor.WHITE, PieceKind.PAWN, 3, 2)
        enemy_left = make_piece(PieceColor.BLACK, PieceKind.PAWN, 2, 1)
        enemy_right = make_piece(PieceColor.BLACK, PieceKind.PAWN, 2, 3)
        board = make_board(pawn, enemy_left, enemy_right)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertIn(Position(2, 1), dests)
        self.assertIn(Position(2, 3), dests)

    def test_no_diagonal_without_enemy(self):
        pawn = make_piece(PieceColor.WHITE, PieceKind.PAWN, 3, 2)
        board = make_board(pawn)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertNotIn(Position(2, 1), dests)
        self.assertNotIn(Position(2, 3), dests)

    def test_no_two_step_move_from_non_start_row(self):
        # Pawn not on its starting row cannot move two steps.
        pawn = make_piece(PieceColor.WHITE, PieceKind.PAWN, 2, 2)
        board = make_board(pawn)
        dests = PawnRule().legal_destinations(board, pawn)
        self.assertNotIn(Position(0, 2), dests)


if __name__ == '__main__':
    unittest.main()

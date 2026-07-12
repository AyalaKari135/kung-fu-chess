import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState


def make_piece(piece_id, color, kind, row, col):
    return Piece(piece_id, color, kind, Position(row, col))


class TestPosition(unittest.TestCase):

    def test_equal_positions(self):
        self.assertEqual(Position(1, 2), Position(1, 2))

    def test_different_row(self):
        self.assertNotEqual(Position(1, 2), Position(2, 2))

    def test_different_col(self):
        self.assertNotEqual(Position(1, 2), Position(1, 3))

    def test_repr(self):
        self.assertIn("row=1", repr(Position(1, 2)))
        self.assertIn("col=2", repr(Position(1, 2)))

    def test_hashable(self):
        positions = {Position(0, 0), Position(0, 0)}
        self.assertEqual(len(positions), 1)


class TestBoard(unittest.TestCase):

    def setUp(self):
        self.board = Board(3, 3)

    def test_dimensions(self):
        self.assertEqual(self.board.rows, 3)
        self.assertEqual(self.board.cols, 3)

    def test_empty_cell(self):
        self.assertTrue(self.board.is_empty(Position(0, 0)))

    def test_get_piece_empty(self):
        self.assertIsNone(self.board.get_piece(Position(0, 0)))

    def test_add_and_get_piece(self):
        piece = make_piece("p1", PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board.add_piece(piece)
        self.assertEqual(self.board.get_piece(Position(0, 0)), piece)

    def test_add_duplicate_raises(self):
        piece1 = make_piece("p1", PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        piece2 = make_piece("p2", PieceColor.BLACK, PieceKind.ROOK, 0, 0)
        self.board.add_piece(piece1)
        with self.assertRaises(ValueError):
            self.board.add_piece(piece2)

    def test_remove_piece(self):
        piece = make_piece("p1", PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board.add_piece(piece)
        self.board.remove_piece(Position(0, 0))
        self.assertTrue(self.board.is_empty(Position(0, 0)))

    def test_move_piece(self):
        piece = make_piece("p1", PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board.add_piece(piece)
        self.board.move_piece(Position(0, 0), Position(0, 2))
        self.assertTrue(self.board.is_empty(Position(0, 0)))
        self.assertEqual(self.board.get_piece(Position(0, 2)), piece)

    def test_is_within_bounds(self):
        self.assertTrue(self.board.is_within_bounds(Position(0, 0)))
        self.assertTrue(self.board.is_within_bounds(Position(2, 2)))
        self.assertFalse(self.board.is_within_bounds(Position(3, 0)))
        self.assertFalse(self.board.is_within_bounds(Position(0, 3)))

    def test_piece_state_lifecycle(self):
        piece = make_piece("p1", PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.assertEqual(piece.state, PieceState.IDLE)
        piece.state = PieceState.MOVING
        self.assertEqual(piece.state, PieceState.MOVING)
        piece.state = PieceState.CAPTURED
        self.assertEqual(piece.state, PieceState.CAPTURED)


if __name__ == '__main__':
    unittest.main()

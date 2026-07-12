import unittest
from kungfu_chess.io.board_io import BoardParser
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceColor, PieceKind


class TestBoardParser(unittest.TestCase):

    def test_parses_rectangular_board(self):
        board = BoardParser().parse("wK . bR\n. . .\n. wN bK")
        self.assertEqual(board.rows, 3)
        self.assertEqual(board.cols, 3)

    def test_dimensions_inferred(self):
        board = BoardParser().parse("wK . . .\n. . . .\n. . . .")
        self.assertEqual(board.rows, 3)
        self.assertEqual(board.cols, 4)

    def test_correct_piece_color_and_kind(self):
        board = BoardParser().parse("wK . .\n. . .")
        piece = board.get_piece(Position(0, 0))
        self.assertEqual(piece.color, PieceColor.WHITE)
        self.assertEqual(piece.kind, PieceKind.KING)

    def test_empty_cell_returns_none(self):
        board = BoardParser().parse("wK . .")
        self.assertIsNone(board.get_piece(Position(0, 1)))

    def test_row_width_mismatch_raises(self):
        with self.assertRaises(ValueError):
            BoardParser().parse("wK .\n.")

    def test_unknown_token_raises(self):
        with self.assertRaises(ValueError):
            BoardParser().parse("wK xX")

    def test_piece_ids_are_unique(self):
        board = BoardParser().parse("wR wB\nwN wQ")
        ids = [board.get_piece(Position(r, c)).piece_id
               for r in range(2) for c in range(2)]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == '__main__':
    unittest.main()

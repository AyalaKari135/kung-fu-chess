import unittest
from kungfu_chess.io.board_io import BoardParser, BoardPrinter
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceColor, PieceKind


class TestBoardParser(unittest.TestCase):

    def test_parses_valid_board(self):
        board = BoardParser().parse("wK . bR\n. . .\n. wN bK")
        self.assertEqual(board.rows, 3)
        self.assertEqual(board.cols, 3)

    def test_correct_piece_at_position(self):
        board = BoardParser().parse("wK . .\n. . .")
        piece = board.get_piece(Position(0, 0))
        self.assertEqual(piece.color, PieceColor.WHITE)
        self.assertEqual(piece.kind, PieceKind.KING)

    def test_empty_cell(self):
        board = BoardParser().parse("wK . .")
        self.assertIsNone(board.get_piece(Position(0, 1)))

    def test_row_width_mismatch(self):
        with self.assertRaises(ValueError):
            BoardParser().parse("wK .\n.")

    def test_unknown_token(self):
        with self.assertRaises(ValueError):
            BoardParser().parse("wK xX")

    def test_dimensions_inferred(self):
        board = BoardParser().parse("wK . . .\n. . . .\n. . . .")
        self.assertEqual(board.rows, 3)
        self.assertEqual(board.cols, 4)


class TestBoardPrinter(unittest.TestCase):

    def test_round_trip(self):
        text = "wK . bR\n. . .\n. wN bK"
        board = BoardParser().parse(text)
        output = BoardPrinter().print(board)
        self.assertEqual(output, text)

    def test_empty_board(self):
        board = BoardParser().parse(". . .\n. . .")
        output = BoardPrinter().print(board)
        self.assertEqual(output, ". . .\n. . .")


if __name__ == '__main__':
    unittest.main()

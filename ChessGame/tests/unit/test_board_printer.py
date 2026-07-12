import unittest
from kungfu_chess.io.board_io import BoardParser, BoardPrinter
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position


class TestBoardPrinter(unittest.TestCase):

    def test_round_trip(self):
        text = "wK . bR\n. . .\n. wN bK"
        board = BoardParser().parse(text)
        self.assertEqual(BoardPrinter().print(board), text)

    def test_empty_board(self):
        board = BoardParser().parse(". . .\n. . .")
        self.assertEqual(BoardPrinter().print(board), ". . .\n. . .")

    def test_logical_output_not_pixel_position(self):
        # print board reflects logical occupancy only
        text = "wR . .\n. . .\n. . bK"
        board = BoardParser().parse(text)
        self.assertEqual(BoardPrinter().print(board), text)

    def test_single_row_board(self):
        text = "wR . bK"
        board = BoardParser().parse(text)
        self.assertEqual(BoardPrinter().print(board), text)


if __name__ == '__main__':
    unittest.main()

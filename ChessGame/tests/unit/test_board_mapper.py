import unittest
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.input.board_mapper import BoardMapper


class TestBoardMapper(unittest.TestCase):

    def setUp(self):
        self.board = Board(3, 3)
        self.mapper = BoardMapper()

    def test_x_0_to_99_maps_col_0(self):
        self.assertEqual(self.mapper.pixel_to_cell(0, 50, self.board), Position(0, 0))
        self.assertEqual(self.mapper.pixel_to_cell(99, 50, self.board), Position(0, 0))

    def test_x_100_to_199_maps_col_1(self):
        self.assertEqual(self.mapper.pixel_to_cell(100, 50, self.board), Position(0, 1))
        self.assertEqual(self.mapper.pixel_to_cell(199, 50, self.board), Position(0, 1))

    def test_y_100_to_199_maps_row_1(self):
        self.assertEqual(self.mapper.pixel_to_cell(50, 100, self.board), Position(1, 0))
        self.assertEqual(self.mapper.pixel_to_cell(50, 199, self.board), Position(1, 0))

    def test_top_left_cell(self):
        self.assertEqual(self.mapper.pixel_to_cell(50, 50, self.board), Position(0, 0))

    def test_outside_board_returns_none(self):
        self.assertIsNone(self.mapper.pixel_to_cell(300, 50, self.board))
        self.assertIsNone(self.mapper.pixel_to_cell(50, 300, self.board))

    def test_negative_coords_return_none(self):
        self.assertIsNone(self.mapper.pixel_to_cell(-1, 50, self.board))


if __name__ == '__main__':
    unittest.main()

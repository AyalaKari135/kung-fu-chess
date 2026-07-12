import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))

def make_board_with(*pieces):
    max_row = max(p.position.row for p in pieces) + 1
    max_col = max(p.position.col for p in pieces) + 1
    board = Board(max(max_row, 3), max(max_col, 3))
    for piece in pieces:
        board.add_piece(piece)
    return board

def make_engine(board):
    return GameEngine(board, RuleEngine(), RealTimeArbiter())


class TestBoardMapper(unittest.TestCase):

    def setUp(self):
        self.board = Board(3, 3)
        self.mapper = BoardMapper()

    def test_top_left_cell(self):
        self.assertEqual(self.mapper.pixel_to_cell(50, 50, self.board), Position(0, 0))

    def test_second_col(self):
        self.assertEqual(self.mapper.pixel_to_cell(150, 50, self.board), Position(0, 1))

    def test_second_row(self):
        self.assertEqual(self.mapper.pixel_to_cell(50, 150, self.board), Position(1, 0))

    def test_boundary_x_99(self):
        self.assertEqual(self.mapper.pixel_to_cell(99, 50, self.board), Position(0, 0))

    def test_boundary_x_100(self):
        self.assertEqual(self.mapper.pixel_to_cell(100, 50, self.board), Position(0, 1))

    def test_outside_board(self):
        self.assertIsNone(self.mapper.pixel_to_cell(999, 999, self.board))

    def test_outside_board_negative(self):
        self.assertIsNone(self.mapper.pixel_to_cell(350, 50, self.board))


class TestController(unittest.TestCase):

    def setUp(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board = make_board_with(rook)
        self.engine = make_engine(self.board)
        self.controller = Controller(BoardMapper(), self.engine)

    def test_first_click_selects_piece(self):
        self.controller.click(50, 50)
        self.assertEqual(self.controller._selected, Position(0, 0))

    def test_first_click_empty_does_nothing(self):
        self.controller.click(150, 50)
        self.assertIsNone(self.controller._selected)

    def test_outside_click_no_selection_ignored(self):
        self.controller.click(999, 999)
        self.assertIsNone(self.controller._selected)

    def test_outside_click_with_selection_cancels(self):
        self.controller.click(50, 50)
        self.controller.click(999, 999)
        self.assertIsNone(self.controller._selected)

    def test_outside_click_with_selection_does_not_call_engine(self):
        self.controller.click(50, 50)
        self.controller.click(999, 999)
        self.assertFalse(self.engine._arbiter.has_active_motion())

    def test_second_click_sends_move(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertTrue(self.engine._arbiter.has_active_motion())

    def test_second_click_clears_selection(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertIsNone(self.controller._selected)

    def test_second_click_illegal_clears_selection(self):
        self.controller.click(50, 50)
        self.controller.click(150, 150)
        self.assertIsNone(self.controller._selected)


if __name__ == '__main__':
    unittest.main()

import unittest
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller
from kungfu_chess.engine.game_engine import MoveResult


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))


class FakeGameEngine:
    def __init__(self, board):
        self.board = board
        self.move_calls = []
        self._result = MoveResult(True, "ok")

    def request_move(self, source, destination):
        self.move_calls.append((source, destination))
        return self._result

    def set_result(self, result):
        self._result = result


class TestController(unittest.TestCase):

    def setUp(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board = Board(3, 3)
        self.board.add_piece(rook)
        self.engine = FakeGameEngine(self.board)
        self.controller = Controller(BoardMapper(), self.engine)

    def test_first_click_on_piece_sets_selection(self):
        self.controller.click(50, 50)
        self.assertEqual(self.controller._selected, Position(0, 0))

    def test_first_click_on_empty_cell_no_selection(self):
        self.controller.click(150, 50)
        self.assertIsNone(self.controller._selected)

    def test_outside_click_with_no_selection_ignored(self):
        self.controller.click(999, 999)
        self.assertIsNone(self.controller._selected)
        self.assertEqual(self.engine.move_calls, [])

    def test_outside_click_with_selection_cancels_selection(self):
        self.controller.click(50, 50)
        self.controller.click(999, 999)
        self.assertIsNone(self.controller._selected)

    def test_outside_click_with_selection_does_not_call_engine(self):
        self.controller.click(50, 50)
        self.controller.click(999, 999)
        self.assertEqual(self.engine.move_calls, [])

    def test_second_click_sends_correct_source_and_destination(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertEqual(self.engine.move_calls, [(Position(0, 0), Position(0, 2))])

    def test_second_click_clears_selection_on_valid_move(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertIsNone(self.controller._selected)

    def test_second_click_clears_selection_on_invalid_move(self):
        self.engine.set_result(MoveResult(False, "illegal_piece_move"))
        self.controller.click(50, 50)
        self.controller.click(150, 150)
        self.assertIsNone(self.controller._selected)


if __name__ == '__main__':
    unittest.main()

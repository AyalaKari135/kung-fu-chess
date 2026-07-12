import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.realtime.motion import Motion
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller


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


class TestRealTimeArbiter(unittest.TestCase):

    def test_no_active_motion_initially(self):
        self.assertFalse(RealTimeArbiter().has_active_motion())

    def test_has_active_motion_after_start(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 2))
        self.assertTrue(arbiter.has_active_motion())

    def test_piece_not_arrived_before_1000ms(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        events = arbiter.advance_time(board, 999)
        self.assertEqual(events, [])
        self.assertTrue(arbiter.has_active_motion())

    def test_piece_arrives_after_1000ms(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        events = arbiter.advance_time(board, 1000)
        self.assertEqual(len(events), 1)
        self.assertFalse(arbiter.has_active_motion())
        self.assertEqual(board.get_piece(Position(0, 1)), rook)

    def test_two_cell_move_takes_2000ms(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 2))
        arbiter.advance_time(board, 1000)
        self.assertTrue(arbiter.has_active_motion())
        arbiter.advance_time(board, 1000)
        self.assertFalse(arbiter.has_active_motion())

    def test_capture_on_arrival(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        enemy = make_piece(PieceColor.BLACK, PieceKind.PAWN, 0, 1)
        board = make_board_with(rook, enemy)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        events = arbiter.advance_time(board, 1000)
        self.assertEqual(events[0].captured_piece, enemy)
        self.assertEqual(enemy.state, PieceState.CAPTURED)

    def test_partial_waits_accumulate(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        arbiter.advance_time(board, 500)
        self.assertTrue(arbiter.has_active_motion())
        arbiter.advance_time(board, 500)
        self.assertFalse(arbiter.has_active_motion())


class TestMotion(unittest.TestCase):

    def test_one_cell_duration(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(rook, Position(0, 0), Position(0, 1))
        self.assertEqual(motion.duration_ms, 1000)

    def test_two_cell_duration(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(rook, Position(0, 0), Position(0, 2))
        self.assertEqual(motion.duration_ms, 2000)

    def test_diagonal_duration(self):
        bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 0, 0)
        motion = Motion.create(bishop, Position(0, 0), Position(2, 2))
        self.assertEqual(motion.duration_ms, 2000)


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

    def test_outside_board(self):
        self.assertIsNone(self.mapper.pixel_to_cell(999, 999, self.board))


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

    def test_second_click_sends_move(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertTrue(self.engine._arbiter.has_active_motion())

    def test_second_click_clears_selection(self):
        self.controller.click(50, 50)
        self.controller.click(250, 50)
        self.assertIsNone(self.controller._selected)


class TestGameEngine(unittest.TestCase):

    def setUp(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        enemy_king = make_piece(PieceColor.BLACK, PieceKind.KING, 0, 2)
        self.board = make_board_with(rook, enemy_king)
        self.engine = make_engine(self.board)

    def test_valid_move_accepted(self):
        result = self.engine.request_move(Position(0, 0), Position(0, 1))
        self.assertTrue(result.is_accepted)
        self.assertEqual(result.reason, "ok")

    def test_invalid_move_rejected(self):
        result = self.engine.request_move(Position(0, 0), Position(1, 1))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "illegal_piece_move")

    def test_motion_in_progress_rejected(self):
        self.engine.request_move(Position(0, 0), Position(0, 1))
        result = self.engine.request_move(Position(0, 0), Position(0, 2))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "motion_in_progress")

    def test_game_over_rejected(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        self.assertTrue(self.engine.game_over)
        result = self.engine.request_move(Position(0, 2), Position(0, 0))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "game_over")

    def test_wait_delegates_to_arbiter(self):
        self.engine.request_move(Position(0, 0), Position(0, 1))
        self.engine.wait(1000)
        self.assertFalse(self.engine._arbiter.has_active_motion())

    def test_king_capture_sets_game_over(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        self.assertTrue(self.engine.game_over)


if __name__ == '__main__':
    unittest.main()

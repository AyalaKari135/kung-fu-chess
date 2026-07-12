import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.realtime.motion import Motion


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))

def make_board_with(*pieces):
    max_row = max(p.position.row for p in pieces) + 1
    max_col = max(p.position.col for p in pieces) + 1
    board = Board(max(max_row, 3), max(max_col, 3))
    for piece in pieces:
        board.add_piece(piece)
    return board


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

    def test_is_complete(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(rook, Position(0, 0), Position(0, 1))
        motion.elapsed_ms = 1000
        self.assertTrue(motion.is_complete())

    def test_not_complete(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(rook, Position(0, 0), Position(0, 1))
        motion.elapsed_ms = 999
        self.assertFalse(motion.is_complete())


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

    def test_partial_waits_accumulate(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        arbiter.advance_time(board, 500)
        self.assertTrue(arbiter.has_active_motion())
        arbiter.advance_time(board, 500)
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

    def test_piece_state_moving_during_motion(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        self.assertEqual(rook.state, PieceState.MOVING)

    def test_piece_state_idle_after_arrival(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_motion(rook, Position(0, 0), Position(0, 1))
        arbiter.advance_time(board, 1000)
        self.assertEqual(rook.state, PieceState.IDLE)


class TestJump(unittest.TestCase):

    def test_piece_state_airborne_after_jump(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        self.assertEqual(rook.state, PieceState.AIRBORNE)

    def test_jump_not_complete_before_1000ms(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        events = arbiter.advance_time(board, 999)
        self.assertEqual(events, [])
        self.assertEqual(rook.state, PieceState.AIRBORNE)

    def test_jump_complete_after_1000ms(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        events = arbiter.advance_time(board, 1000)
        self.assertEqual(len(events), 1)
        self.assertEqual(rook.state, PieceState.IDLE)

    def test_jump_landing_no_capture(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        events = arbiter.advance_time(board, 1000)
        self.assertIsNone(events[0].captured_piece)

    def test_enemy_moving_to_airborne_cell_is_captured(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        enemy = make_piece(PieceColor.BLACK, PieceKind.ROOK, 0, 1)
        board = make_board_with(rook, enemy)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        arbiter.start_motion(enemy, Position(0, 1), Position(0, 0))
        arbiter.advance_time(board, 1000)
        self.assertEqual(enemy.state, PieceState.CAPTURED)
        self.assertIsNone(board.get_piece(Position(0, 1)))

    def test_friendly_moving_to_airborne_cell_is_captured(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        friendly = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 0, 1)
        board = make_board_with(rook, friendly)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        arbiter.start_motion(friendly, Position(0, 1), Position(0, 0))
        arbiter.advance_time(board, 1000)
        self.assertEqual(friendly.state, PieceState.CAPTURED)
        self.assertIsNone(board.get_piece(Position(0, 1)))

    def test_partial_waits_accumulate_for_jump(self):
        rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        board = make_board_with(rook)
        arbiter = RealTimeArbiter()
        arbiter.start_jump(rook, Position(0, 0))
        arbiter.advance_time(board, 500)
        self.assertEqual(rook.state, PieceState.AIRBORNE)
        arbiter.advance_time(board, 500)
        self.assertEqual(rook.state, PieceState.IDLE)


class TestJumpInGameEngine(unittest.TestCase):
    pass


if __name__ == '__main__':
    unittest.main()

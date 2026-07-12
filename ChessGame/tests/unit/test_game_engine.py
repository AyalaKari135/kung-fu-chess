import unittest
from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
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

    def test_game_over_checked_before_rule_engine(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        result = self.engine.request_move(Position(0, 2), Position(0, 0))
        self.assertEqual(result.reason, "game_over")

    def test_wait_delegates_to_arbiter(self):
        self.engine.request_move(Position(0, 0), Position(0, 1))
        self.engine.wait(1000)
        self.assertFalse(self.engine._arbiter.has_active_motion())

    def test_king_capture_sets_game_over(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        self.assertTrue(self.engine.game_over)

    def test_invalid_move_does_not_start_motion(self):
        self.engine.request_move(Position(0, 0), Position(1, 1))
        self.assertFalse(self.engine._arbiter.has_active_motion())

    def test_snapshot_contains_pieces(self):
        snapshot = self.engine.snapshot()
        self.assertEqual(snapshot.board_rows, self.board.rows)
        self.assertEqual(snapshot.board_cols, self.board.cols)
        self.assertEqual(len(snapshot.pieces), 2)
        self.assertFalse(snapshot.game_over)

    def test_snapshot_is_readonly(self):
        snapshot = self.engine.snapshot()
        self.assertIsInstance(snapshot.pieces, tuple)

    def test_snapshot_reflects_game_over(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        snapshot = self.engine.snapshot()
        self.assertTrue(snapshot.game_over)


class TestGameEngineJump(unittest.TestCase):

    def setUp(self):
        self.rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        self.board = make_board_with(self.rook)
        self.engine = make_engine(self.board)

    def test_jump_accepted(self):
        result = self.engine.request_jump(Position(0, 0))
        self.assertTrue(result.is_accepted)
        self.assertEqual(result.reason, "ok")

    def test_jump_rejected_when_game_over(self):
        enemy_king = make_piece(PieceColor.BLACK, PieceKind.KING, 0, 2)
        self.board.add_piece(enemy_king)
        self.engine.request_move(Position(0, 0), Position(0, 2))
        self.engine.wait(2000)
        result = self.engine.request_jump(Position(0, 2))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "game_over")

    def test_jump_rejected_when_no_piece(self):
        result = self.engine.request_jump(Position(1, 1))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "no_piece")

    def test_jump_rejected_when_piece_moving(self):
        self.engine.request_move(Position(0, 0), Position(0, 2))
        result = self.engine.request_jump(Position(0, 0))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "piece_not_idle")

    def test_jump_rejected_when_already_airborne(self):
        self.engine.request_jump(Position(0, 0))
        result = self.engine.request_jump(Position(0, 0))
        self.assertFalse(result.is_accepted)
        self.assertEqual(result.reason, "piece_not_idle")


if __name__ == '__main__':
    unittest.main()

import unittest
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.realtime.motion import MS_PER_CELL
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.engine.game_engine import GameEngine


def make_piece(color, kind, row, col):
    return Piece(f"{color.value}{kind.value}", color, kind, Position(row, col))


def make_board(*pieces, rows=8, cols=8):
    board = Board(rows, cols)
    for p in pieces:
        board.add_piece(p)
    return board


def make_engine(board):
    return GameEngine(board, RuleEngine(), RealTimeArbiter())


class TestEnemyCollision(unittest.TestCase):

    def test_later_arrival_captures_earlier_at_same_cell(self):
        # wR moves from (0,0) to (0,4): arrives at (0,2) at t=2000
        # bR moves from (0,7) to (0,2): arrives at (0,2) at t=5000 (later)
        # bR arrives later → bR wins, wR is captured
        white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        black_rook = make_piece(PieceColor.BLACK, PieceKind.ROOK, 0, 7)
        board = make_board(white_rook, black_rook)
        engine = make_engine(board)

        engine.request_move(Position(0, 0), Position(0, 4))
        engine.request_move(Position(0, 7), Position(0, 2))

        # advance past both arrivals
        engine.wait(8000)

        # white rook should be captured (arrived at (0,2) earlier)
        self.assertEqual(white_rook.state, PieceState.CAPTURED)
        # black rook should be alive at (0,2)
        self.assertEqual(black_rook.state, PieceState.IDLE)
        self.assertEqual(board.get_piece(Position(0, 2)), black_rook)

    def test_earlier_arrival_is_captured_by_later(self):
        # wR starts at (0,0) → (0,6): arrives at (0,3) at t=3000
        # bR starts at (0,7) → (0,3): arrives at (0,3) at t=4000 (later)
        # bR arrives later → bR wins
        white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        black_rook = make_piece(PieceColor.BLACK, PieceKind.ROOK, 0, 7)
        board = make_board(white_rook, black_rook)
        engine = make_engine(board)

        engine.request_move(Position(0, 0), Position(0, 6))
        engine.request_move(Position(0, 7), Position(0, 3))

        engine.wait(8000)

        self.assertEqual(white_rook.state, PieceState.CAPTURED)
        self.assertEqual(black_rook.state, PieceState.IDLE)
        self.assertIsNotNone(board.get_piece(Position(0, 3)))


class TestFriendlyCollision(unittest.TestCase):

    def test_later_friendly_gets_stuck_at_previous_cell(self):
        # wR moves from (0,0) to (0,7): passes (0,4) at t=4000
        # wQ moves from (7,4) to (0,4): arrives at (0,4) at t=7000 (later)
        # wQ arrives later at (0,4) → wQ gets stuck before (0,4)
        white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        white_queen = make_piece(PieceColor.WHITE, PieceKind.QUEEN, 7, 4)
        board = make_board(white_rook, white_queen)
        engine = make_engine(board)

        engine.request_move(Position(0, 0), Position(0, 7))
        engine.request_move(Position(7, 4), Position(0, 4))

        engine.wait(10000)

        # rook should reach its destination
        self.assertEqual(white_rook.state, PieceState.IDLE)
        self.assertEqual(board.get_piece(Position(0, 7)), white_rook)
        # queen should be stuck — not at (0,4) and not captured
        self.assertEqual(white_queen.state, PieceState.IDLE)
        self.assertNotEqual(white_queen.position, Position(0, 4))

    def test_earlier_friendly_passes_through_unaffected(self):
        # wR moves from (0,0) to (0,7): passes (0,4) at t=4000 (earlier)
        # wQ moves from (7,4) to (0,4): arrives at (0,4) at t=7000 (later)
        # wR passed (0,4) first → wR is unaffected, wQ gets stuck
        white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        white_queen = make_piece(PieceColor.WHITE, PieceKind.QUEEN, 7, 4)
        board = make_board(white_rook, white_queen)
        engine = make_engine(board)

        engine.request_move(Position(0, 0), Position(0, 7))
        engine.request_move(Position(7, 4), Position(0, 4))

        engine.wait(10000)

        # rook arrived first at (0,4) → continues to (0,7)
        self.assertEqual(board.get_piece(Position(0, 7)), white_rook)
        # queen is stuck somewhere before (0,4)
        self.assertNotEqual(white_queen.position, Position(0, 4))
        self.assertNotEqual(white_queen.state, PieceState.CAPTURED)

    def test_friendly_pieces_on_non_intersecting_paths_both_arrive(self):
        # wR moves (0,0)→(0,3), wB moves (3,3)→(0,0): paths don't share a cell
        white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        white_bishop = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 3, 3)
        board = make_board(white_rook, white_bishop)
        engine = make_engine(board)

        engine.request_move(Position(0, 0), Position(0, 3))
        engine.request_move(Position(3, 3), Position(0, 0))

        engine.wait(5000)

        self.assertEqual(white_rook.state, PieceState.IDLE)
        self.assertEqual(white_bishop.state, PieceState.IDLE)
        self.assertEqual(board.get_piece(Position(0, 3)), white_rook)
        self.assertEqual(board.get_piece(Position(0, 0)), white_bishop)


class TestArrivalTimeCalculation(unittest.TestCase):

    def test_arrival_time_at_intermediate_cell(self):
        from kungfu_chess.realtime.motion import Motion
        piece = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(piece, Position(0, 0), Position(0, 7), start_time_ms=0)
        # cell (0,3) is 3 steps from source → arrival at t=3000
        self.assertEqual(motion.arrival_time_at(Position(0, 3)), 3 * MS_PER_CELL)

    def test_arrival_time_with_nonzero_start(self):
        from kungfu_chess.realtime.motion import Motion
        piece = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        motion = Motion.create(piece, Position(0, 0), Position(0, 4), start_time_ms=500)
        # cell (0,2) is 2 steps → arrival at 500 + 2000 = 2500
        self.assertEqual(motion.arrival_time_at(Position(0, 2)), 2500)

    def test_path_cells_horizontal(self):
        arbiter = RealTimeArbiter()
        piece = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
        from kungfu_chess.realtime.motion import Motion
        motion = Motion.create(piece, Position(0, 0), Position(0, 3))
        cells = arbiter._path_cells(motion)
        self.assertEqual(cells, [Position(0, 1), Position(0, 2), Position(0, 3)])

    def test_path_cells_diagonal(self):
        arbiter = RealTimeArbiter()
        piece = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 0, 0)
        from kungfu_chess.realtime.motion import Motion
        motion = Motion.create(piece, Position(0, 0), Position(3, 3))
        cells = arbiter._path_cells(motion)
        self.assertEqual(cells, [Position(1, 1), Position(2, 2), Position(3, 3)])


if __name__ == '__main__':
    unittest.main()

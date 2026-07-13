from dataclasses import dataclass
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceKind, PieceState
from kungfu_chess.model.game_state import GameSnapshot, PieceSnapshot
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter


# Result of a move or jump request. reason is "ok" or a stable rejection string.
@dataclass(frozen=True)
class MoveResult:
    is_accepted: bool
    reason: str


# Coordinates Board, RuleEngine, and RealTimeArbiter. Public command boundary for Controller and TextTestRunner.
class GameEngine:
    def __init__(self, board: Board, rule_engine: RuleEngine, arbiter: RealTimeArbiter):
        self.board = board
        self._rule_engine = rule_engine
        self._arbiter = arbiter
        self.game_over = False

    # Validates and starts a move. Rejects if game is over or move is illegal.
    def request_move(self, source: Position, destination: Position) -> MoveResult:
        if self.game_over:
            return MoveResult(False, "game_over")
        validation = self._rule_engine.validate_move(self.board, source, destination)
        if not validation.is_valid:
            return MoveResult(False, validation.reason)
        piece = self.board.get_piece(source)
        self._arbiter.start_motion(piece, source, destination)
        return MoveResult(True, "ok")

    # Makes a piece airborne. Any piece arriving at its cell will be captured.
    def request_jump(self, source: Position) -> MoveResult:
        if self.game_over:
            return MoveResult(False, "game_over")
        piece = self.board.get_piece(source)
        if piece is None:
            return MoveResult(False, "no_piece")
        if piece.state != PieceState.IDLE:
            return MoveResult(False, "piece_not_idle")
        self._arbiter.start_jump(piece, source)
        return MoveResult(True, "ok")

    # Advances simulated time and sets game_over if a king was captured.
    def wait(self, ms: int) -> None:
        arrival_events = self._arbiter.advance_time(self.board, ms)
        for event in arrival_events:
            if event.captured_piece and event.captured_piece.kind == PieceKind.KING:
                self.game_over = True

    # Returns a read-only snapshot of the current game state for the renderer.
    def snapshot(self, selected_cell=None) -> GameSnapshot:
        pieces = tuple(
            PieceSnapshot(p.piece_id, p.color, p.kind, p.position.row, p.position.col, p.state)
            for p in self.board._cells.values()
        )
        return GameSnapshot(self.board.rows, self.board.cols, pieces, selected_cell, self.game_over)

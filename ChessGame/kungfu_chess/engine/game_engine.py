from dataclasses import dataclass, field
from typing import Callable, List
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceKind, PieceState
from kungfu_chess.model.game_state import GameSnapshot, PieceSnapshot
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter


@dataclass(frozen=True)
class MoveResult:
    is_accepted: bool
    reason: str


@dataclass(frozen=True)
class SettlementEvent:
    src: tuple
    dst: tuple
    piece_kind: str
    piece_color: str
    captured_piece_kind: str | None  # None if no capture


# Coordinates Board, RuleEngine, and RealTimeArbiter. Public command boundary for Controller and TextTestRunner.
class GameEngine:
    def __init__(self, board: Board, rule_engine: RuleEngine, arbiter: RealTimeArbiter):
        self.board = board
        self._rule_engine = rule_engine
        self._arbiter = arbiter
        self.game_over = False
        self._observers: List[Callable[[SettlementEvent], None]] = []

    # Registers an observer callback for settlement events.
    def add_observer(self, callback: Callable[[SettlementEvent], None]) -> None:
        self._observers.append(callback)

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
            if event.piece.state != PieceState.CAPTURED:
                se = SettlementEvent(
                    src=(event.piece.position.row, event.piece.position.col),
                    dst=(event.destination.row, event.destination.col),
                    piece_kind=event.piece.kind.value,
                    piece_color=event.piece.color.value,
                    captured_piece_kind=event.captured_piece.kind.value if event.captured_piece else None,
                )
                for obs in self._observers:
                    obs(se)

    # Returns a read-only snapshot of the current game state for the renderer.
    def snapshot(self, selected_cell=None) -> GameSnapshot:
        pieces = []
        for p in self.board._cells.values():
            visual = self._arbiter.get_visual_position(p.piece_id, self._arbiter._current_time_ms)
            if visual is not None:
                vrow, vcol = visual
            else:
                vrow, vcol = float(p.position.row), float(p.position.col)
            rf = self._arbiter.get_rest_fraction(p.piece_id)
            pieces.append(PieceSnapshot(p.piece_id, p.color, p.kind, p.position.row, p.position.col, p.state, vrow, vcol, rf))
        return GameSnapshot(self.board.rows, self.board.cols, tuple(pieces), selected_cell, self.game_over)

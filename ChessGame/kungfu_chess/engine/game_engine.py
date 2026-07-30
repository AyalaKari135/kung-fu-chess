from dataclasses import dataclass
from typing import Callable, List
from kungfu_chess.model.board import Board
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceKind, PieceState
from kungfu_chess.model.game_state import GameSnapshot
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.realtime.motion import build_path
from kungfu_chess.engine.snapshot_builder import build_snapshot


@dataclass(frozen=True)
class MoveResult:
    is_accepted: bool
    reason: str
    path: list = None


@dataclass(frozen=True)
class SettlementEvent:
    src: tuple
    dst: tuple
    piece_kind: str
    piece_color: str
    captured_piece_kind: str | None


class GameEngine:
    def __init__(self, board: Board, rule_engine: RuleEngine, arbiter: RealTimeArbiter):
        self.board = board
        self._rule_engine = rule_engine
        self._arbiter = arbiter
        self.game_over = False
        self._observers: List[Callable[[SettlementEvent], None]] = []

    def add_observer(self, callback: Callable[[SettlementEvent], None]) -> None:
        self._observers.append(callback)

    def request_move(self, source: Position, destination: Position) -> MoveResult:
        if self.game_over:
            return MoveResult(False, "game_over")
        piece = self.board.get_piece(source)
        _allowed = (PieceState.IDLE, PieceState.LONG_REST, PieceState.SHORT_REST)
        if piece is not None and piece.state not in _allowed:
            return MoveResult(False, "motion_in_progress")
        if piece is not None and self._arbiter.get_rest_fraction(piece.piece_id) > 0:
            return MoveResult(False, "resting")
        validation = self._rule_engine.validate_move(self.board, source, destination)
        if not validation.is_valid:
            return MoveResult(False, validation.reason)
        path = build_path(source, destination, piece.kind)
        self._arbiter.start_motion(piece, source, destination)
        return MoveResult(True, "ok", path)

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

    def wait(self, ms: int) -> None:
        arrival_events = self._arbiter.advance_time(self.board, ms)
        for event in arrival_events:
            king_captured = (
                (event.captured_piece and event.captured_piece.kind == PieceKind.KING)
                or (event.piece.kind == PieceKind.KING and event.piece.state == PieceState.CAPTURED)
            )
            kings = [p for p in self.board._cells.values() if p.kind == PieceKind.KING]
            if king_captured or len(kings) < 2:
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

    def snapshot(self, selected_cell=None) -> GameSnapshot:
        return build_snapshot(
            self.board, self._arbiter, selected_cell,
            countdown=getattr(self, '_countdown', None),
            game_start_at=getattr(self, '_game_start_at', None),
            game_over=self.game_over,
        )

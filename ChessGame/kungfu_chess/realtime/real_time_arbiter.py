from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceState
from kungfu_chess.realtime.motion import Motion, MS_PER_CELL

JUMP_DURATION_MS = MS_PER_CELL

@dataclass
class ArrivalEvent:
    piece: Piece
    destination: Position
    captured_piece: Optional[Piece]

@dataclass
class Jump:
    piece: Piece
    position: Position
    elapsed_ms: int = 0

    def is_complete(self) -> bool:
        return self.elapsed_ms >= JUMP_DURATION_MS

class RealTimeArbiter:
    def __init__(self):
        self._active_motion: Optional[Motion] = None
        self._active_jumps: List[Jump] = []

    def has_active_motion(self) -> bool:
        return self._active_motion is not None

    def start_motion(self, piece: Piece, source: Position, destination: Position) -> None:
        piece.state = PieceState.MOVING
        self._active_motion = Motion.create(piece, source, destination)

    def start_jump(self, piece: Piece, position: Position) -> None:
        piece.state = PieceState.AIRBORNE
        self._active_jumps.append(Jump(piece, position))

    def advance_time(self, board, ms: int) -> List[ArrivalEvent]:
        events = []
        events.extend(self._advance_motion(board, ms))
        events.extend(self._advance_jumps(board, ms))
        return events

    def _advance_motion(self, board, ms: int) -> List[ArrivalEvent]:
        if self._active_motion is None:
            return []
        self._active_motion.elapsed_ms += ms
        if not self._active_motion.is_complete():
            return []
        motion = self._active_motion
        self._active_motion = None
        occupant = board.get_piece(motion.destination)
        if occupant is not None and occupant.state == PieceState.AIRBORNE:
            motion.piece.state = PieceState.CAPTURED
            board.remove_piece(motion.source)
            return [ArrivalEvent(motion.piece, motion.destination, None)]
        captured_piece = occupant
        if captured_piece is not None:
            captured_piece.state = PieceState.CAPTURED
            board.remove_piece(motion.destination)
        board.move_piece(motion.source, motion.destination)
        motion.piece.state = PieceState.IDLE
        self._promote_if_needed(board, motion.piece)
        return [ArrivalEvent(motion.piece, motion.destination, captured_piece)]

    def _advance_jumps(self, board, ms: int) -> List[ArrivalEvent]:
        events = []
        still_jumping = []
        for jump in self._active_jumps:
            jump.elapsed_ms += ms
            if jump.is_complete():
                jump.piece.state = PieceState.IDLE
                events.append(ArrivalEvent(jump.piece, jump.position, None))
            else:
                still_jumping.append(jump)
        self._active_jumps = still_jumping
        return events

    def _promote_if_needed(self, board, piece: Piece) -> None:
        from kungfu_chess.model.piece import PieceKind
        if piece.kind != PieceKind.PAWN:
            return
        promotion_row = 0 if piece.color.value == 'w' else board.rows - 1
        if piece.position.row == promotion_row:
            piece.kind = PieceKind.QUEEN

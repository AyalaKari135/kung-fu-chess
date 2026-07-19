from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceState
from kungfu_chess.realtime.motion import Motion, MS_PER_CELL

JUMP_DURATION_MS = MS_PER_CELL
LONG_REST_MS  = 5000
SHORT_REST_MS = 2000


# Emitted when a moving piece reaches its destination.
@dataclass
class ArrivalEvent:
    piece: Piece
    destination: Position
    captured_piece: Optional[Piece]


# Tracks a piece that is airborne. Any piece arriving at its cell is captured.
@dataclass
class Jump:
    piece: Piece
    position: Position
    elapsed_ms: int = 0

    def is_complete(self) -> bool:
        return self.elapsed_ms >= JUMP_DURATION_MS


# Tracks a piece that is resting after a move or jump.
@dataclass
class Rest:
    piece: Piece
    rest_until_ms: int
    total_ms: int

    def fraction_remaining(self, current_ms: int) -> float:
        remaining = max(0, self.rest_until_ms - current_ms)
        return remaining / self.total_ms if self.total_ms > 0 else 0.0

    def is_complete(self, current_ms: int) -> bool:
        return current_ms >= self.rest_until_ms


# Manages all active motions and jumps. Board stores only logical occupancy.
class RealTimeArbiter:
    def __init__(self):
        self._active_motions: List[Motion] = []
        self._active_jumps: List[Jump] = []
        self._active_rests: List[Rest] = []
        self._current_time_ms: int = 0

    # Returns the interpolated (row, col) floats for a moving piece, or None if not moving.
    def get_visual_position(self, piece_id: str, current_time_ms: int):
        for motion in self._active_motions:
            if motion.piece.piece_id == piece_id:
                pos = motion.current_cell(current_time_ms)
                return pos.row, pos.col
        return None

    # Returns the rest_fraction for a piece (1.0=just started, 0.0=done), or 0.0 if not resting.
    def get_rest_fraction(self, piece_id: str) -> float:
        for rest in self._active_rests:
            if rest.piece.piece_id == piece_id:
                return rest.fraction_remaining(self._current_time_ms)
        return 0.0

    # Returns True if any motion is currently in progress.
    def has_active_motion(self) -> bool:
        return len(self._active_motions) > 0

    # Starts a motion for a validated move and marks the piece as MOVING.
    def start_motion(self, piece: Piece, source: Position, destination: Position) -> None:
        piece.state = PieceState.MOVING
        self._active_motions.append(Motion.create(piece, source, destination, self._current_time_ms))

    # Starts a jump and marks the piece as AIRBORNE.
    def start_jump(self, piece: Piece, position: Position) -> None:
        piece.state = PieceState.AIRBORNE
        self._active_jumps.append(Jump(piece, position))

    # Advances all motions and jumps by ms milliseconds and returns arrival events.
    def advance_time(self, board, ms: int) -> List[ArrivalEvent]:
        self._current_time_ms += ms
        events = []
        events.extend(self._advance_motions(board, ms))
        events.extend(self._advance_jumps(board, ms))
        self._advance_rests()
        return events

    # Advances rests and transitions completed ones to IDLE.
    def _advance_rests(self) -> None:
        still_resting = []
        for rest in self._active_rests:
            if rest.is_complete(self._current_time_ms):
                rest.piece.state = PieceState.IDLE
                rest.piece.just_landed = False
            else:
                still_resting.append(rest)
        self._active_rests = still_resting

    # Starts a long rest for a piece after a move.
    def _start_long_rest(self, piece: Piece) -> None:
        piece.state = PieceState.LONG_REST
        self._active_rests.append(Rest(piece, self._current_time_ms + LONG_REST_MS, LONG_REST_MS))

    # Starts a short rest for a piece after a jump — marks it as just_landed.
    def _start_short_rest(self, piece: Piece) -> None:
        piece.state = PieceState.SHORT_REST
        piece.just_landed = True
        self._active_rests.append(Rest(piece, self._current_time_ms + SHORT_REST_MS, SHORT_REST_MS))

    # Advances all active motions, resolves collisions, then resolves arrivals.
    def _advance_motions(self, board, ms: int) -> List[ArrivalEvent]:
        for motion in self._active_motions:
            motion.elapsed_ms += ms

        self._resolve_motion_vs_motion(board)

        events = []
        still_moving = []
        for motion in self._active_motions:
            if motion.is_complete():
                event = self._resolve_arrival(board, motion)
                if event:
                    events.append(event)
            else:
                still_moving.append(motion)
        self._active_motions = still_moving
        return events

    # Detects pairs of moving pieces sharing a path cell and resolves by arrival time.
    def _resolve_motion_vs_motion(self, board) -> None:
        to_stop = []
        for i in range(len(self._active_motions)):
            for j in range(i + 1, len(self._active_motions)):
                a = self._active_motions[i]
                b = self._active_motions[j]
                if any(m is a or m is b for m, _ in to_stop):
                    continue
                collision_pos = self._find_collision_point(a, b)
                if collision_pos is None:
                    continue
                time_a = a.arrival_time_at(collision_pos)
                time_b = b.arrival_time_at(collision_pos)
                if a.piece.color == b.piece.color:
                    loser = a if time_a > time_b else b
                    to_stop.append((loser, collision_pos))
                else:
                    loser = a if time_a < time_b else b
                    to_stop.append((loser, collision_pos))
        for motion, collision_pos in to_stop:
            self._stop_motion_before(board, motion, collision_pos)

    # Returns the shared cell where the two motions are most likely to collide.
    # Picks the cell with the smallest |arrival time difference|.
    # Tie-break: the cell where the piece that started LATER arrives after the other
    # (i.e. the cell deepest in the path of the later-starting piece).
    def _find_collision_point(self, a: Motion, b: Motion) -> Optional[Position]:
        path_a = self._path_cells(a)
        path_b = self._path_cells(b)
        shared = set(path_a) & set(path_b)
        if not shared:
            return None
        # Identify which motion started later; use its path depth as tie-break.
        if a.start_time_ms >= b.start_time_ms:
            later_path = path_a
        else:
            later_path = path_b
        def sort_key(p):
            ta = a.arrival_time_at(p)
            tb = b.arrival_time_at(p)
            depth = later_path.index(p) if p in later_path else -1
            return (abs(ta - tb), -depth)
        return min(shared, key=sort_key)

    # Returns all cells a motion passes through (source excluded, destination included).
    # Knights jump directly — no intermediate cells.
    def _path_cells(self, motion: Motion) -> List[Position]:
        from kungfu_chess.model.piece import PieceKind
        if motion.piece.kind == PieceKind.KNIGHT:
            return [motion.destination]
        cells = []
        row, col = motion.source.row, motion.source.col
        dr = 0 if motion.destination.row == row else (1 if motion.destination.row > row else -1)
        dc = 0 if motion.destination.col == col else (1 if motion.destination.col > col else -1)
        row += dr
        col += dc
        while True:
            cells.append(Position(row, col))
            if row == motion.destination.row and col == motion.destination.col:
                break
            row += dr
            col += dc
        return cells

    # Stops a motion one cell before the collision point. Friendly stays; enemy is captured.
    def _stop_motion_before(self, board, motion: Motion, collision_pos: Position) -> None:
        self._active_motions = [m for m in self._active_motions if m is not motion]
        path = self._path_cells(motion)
        idx = path.index(collision_pos)
        stop_pos = motion.source if idx == 0 else path[idx - 1]
        motion.piece.state = PieceState.IDLE
        if stop_pos == motion.source:
            # piece never left its source cell
            pass
        else:
            board.move_piece(motion.source, stop_pos)

    # Resolves a completed motion: handles airborne capture, enemy capture, and normal arrival.
    def _resolve_arrival(self, board, motion: Motion) -> Optional[ArrivalEvent]:
        occupant = board.get_piece(motion.destination)
        if occupant is not None and (occupant.state == PieceState.AIRBORNE or occupant.just_landed):
            # Arriving piece is captured by the jumping/just-landed piece.
            motion.piece.state = PieceState.CAPTURED
            board.remove_piece(motion.source)
            return ArrivalEvent(motion.piece, motion.destination, None)
        captured_piece = occupant
        if captured_piece is not None:
            captured_piece.state = PieceState.CAPTURED
            board.remove_piece(motion.destination)
        board.move_piece(motion.source, motion.destination)
        motion.piece.state = PieceState.IDLE
        self._promote_if_needed(board, motion.piece)
        self._start_long_rest(motion.piece)
        return ArrivalEvent(motion.piece, motion.destination, captured_piece)

    # Advances all jumps and resolves any that have completed.
    def _advance_jumps(self, board, ms: int) -> List[ArrivalEvent]:
        events = []
        still_jumping = []
        for jump in self._active_jumps:
            jump.elapsed_ms += ms
            if jump.is_complete():
                self._start_short_rest(jump.piece)
                events.append(ArrivalEvent(jump.piece, jump.position, None))
            else:
                still_jumping.append(jump)
        self._active_jumps = still_jumping
        return events

    # Promotes a pawn to queen when it reaches the opponent's back rank.
    def _promote_if_needed(self, board, piece: Piece) -> None:
        from kungfu_chess.model.piece import PieceKind
        if piece.kind != PieceKind.PAWN:
            return
        promotion_row = 0 if piece.color.value == 'w' else board.rows - 1
        if piece.position.row == promotion_row:
            piece.kind = PieceKind.QUEEN

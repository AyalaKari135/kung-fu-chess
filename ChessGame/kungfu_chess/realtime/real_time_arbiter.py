from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceState, PieceKind
from kungfu_chess.realtime.motion import Motion, MS_PER_CELL

JUMP_DURATION_MS = MS_PER_CELL
LONG_REST_MS = 3000
SHORT_REST_MS = 2000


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


class RealTimeArbiter:
    def __init__(self):
        self._active_motions: List[Motion] = []
        self._active_jumps: List[Jump] = []
        self._active_rests: List[Rest] = []
        self._current_time_ms: int = 0
        self.on_step = None

    def get_visual_position(self, piece_id: str, current_time_ms: int):
        for motion in self._active_motions:
            if motion.piece.piece_id == piece_id:
                pos = motion.current_cell(current_time_ms)
                return pos.row, pos.col
        return None

    def get_rest_fraction(self, piece_id: str) -> float:
        for rest in self._active_rests:
            if rest.piece.piece_id == piece_id:
                return rest.fraction_remaining(self._current_time_ms)
        return 0.0

    def has_active_motion(self) -> bool:
        return len(self._active_motions) > 0

    def start_motion(self, piece: Piece, source: Position, destination: Position) -> None:
        piece.state = PieceState.MOVING
        self._active_motions.append(Motion.create(piece, source, destination, self._current_time_ms))

    def cancel_motion(self, piece_id: str) -> None:
        self._active_motions = [m for m in self._active_motions if m.piece.piece_id != piece_id]

    def start_jump(self, piece: Piece, position: Position) -> None:
        piece.state = PieceState.AIRBORNE
        self._active_jumps.append(Jump(piece, position))

    def advance_time(self, board, ms: int) -> List[ArrivalEvent]:
        """Advance time in MS_PER_CELL steps so collision detection works correctly."""
        events = []
        remaining = ms
        while remaining > 0:
            step = min(remaining, MS_PER_CELL)
            self._current_time_ms += step
            events.extend(self._advance_motions(board))
            events.extend(self._advance_jumps(board, step))
            self._advance_rests()
            remaining -= step
        return events

    def _advance_rests(self) -> None:
        still_resting = []
        for rest in self._active_rests:
            if rest.is_complete(self._current_time_ms):
                rest.piece.state = PieceState.IDLE
                rest.piece.just_landed = False
            else:
                still_resting.append(rest)
        self._active_rests = still_resting

    def _start_long_rest(self, piece: Piece) -> None:
        piece.state = PieceState.LONG_REST
        self._active_rests.append(Rest(piece,
                                       self._current_time_ms + LONG_REST_MS,
                                       LONG_REST_MS))

    def _start_short_rest(self, piece: Piece) -> None:
        piece.state = PieceState.SHORT_REST
        piece.just_landed = True
        self._active_rests.append(Rest(piece,
                                       self._current_time_ms + SHORT_REST_MS,
                                       SHORT_REST_MS))

    def _path_cells(self, motion: Motion) -> list:
        return [motion.destination] + list(motion.remaining_path)

    def _arrival_time_at(self, motion: Motion, pos: Position) -> int:
        """Absolute time when motion will reach pos."""
        return motion.arrival_time_at(pos)

    def _will_arrive_at(self, motion: Motion, pos: Position) -> bool:
        return pos in ([motion.destination] + list(motion.remaining_path))

    def _advance_motions(self, board) -> List[ArrivalEvent]:
        events = []
        changed = True
        while changed:
            changed = False
            for motion in self._active_motions:
                motion.elapsed_ms = self._current_time_ms - motion.start_time_ms
            still_moving = []
            for motion in self._active_motions:
                if motion.piece.state == PieceState.CAPTURED:
                    changed = True
                    continue
                if not motion.is_complete():
                    still_moving.append(motion)
                    continue
                changed = True
                result, next_m = self._resolve_step(board, motion)
                if result == "captured":
                    events.append(ArrivalEvent(motion.piece, motion.destination, None))
                elif result == "arrived":
                    events.append(ArrivalEvent(motion.piece, motion.destination,
                                               getattr(motion, '_captured', None)))
                elif result == "continue":
                    still_moving.append(next_m)
                # "blocked" — piece stops, no event
            self._active_motions = still_moving
        return events

    def _resolve_step(self, board, motion: Motion):
        src = motion.source
        dst = motion.destination
        is_final = not motion.remaining_path
        occupant = board.get_piece(dst)

        # airborne/just-landed piece always captures anything arriving
        if occupant is not None and (occupant.state == PieceState.AIRBORNE or occupant.just_landed):
            motion.piece.state = PieceState.CAPTURED
            board.remove_piece(src)
            return "captured", None

        # ── INTERMEDIATE CELL ──────────────────────────────────────────
        if not is_final:
            # stop here only if this cell is the FINAL dest of another piece arriving later
            def _final_dest(m: Motion) -> Position:
                return m.remaining_path[-1] if m.remaining_path else m.destination

            later_at_this = [
                m for m in self._active_motions
                if m.piece is not motion.piece
                and m.piece.state != PieceState.CAPTURED
                and _final_dest(m) == dst
                and m.arrival_time_at(_final_dest(m)) > self._current_time_ms
            ]
            # stop if any enemy has this cell as their final destination (arrives later)
            later_enemy_here = next(
                (m for m in later_at_this if m.piece.color != motion.piece.color),
                None
            )

            if later_enemy_here is not None:
                # stop here so enemy can capture us
                board.move_piece(motion.piece.position, dst)
                motion.piece.state = PieceState.IDLE
                self._promote_if_needed(board, motion.piece)
                motion._captured = None
                self._start_long_rest(motion.piece)
                return "arrived", None

            # truly free intermediate cell — pass through without updating board
            next_m = self._make_next(motion)
            if self.on_step is not None:
                self.on_step(motion.piece, src, dst)
            return "continue", next_m

        # ── FINAL CELL only ──────────────────────────────────────────

        # simultaneous arrival at final dest
        same_tick = [
            m for m in self._active_motions
            if m.piece is not motion.piece
            and m.destination == dst
            and not m.remaining_path          # also at their final
            and m.is_complete()
            and m.piece.state != PieceState.CAPTURED
        ]
        if same_tick:
            other = same_tick[0]
            if other.piece.color != motion.piece.color:
                motion.piece.state = PieceState.CAPTURED
                board.remove_piece(src)
                return "captured", None
            else:
                motion.piece.state = PieceState.IDLE
                self._start_long_rest(motion.piece)
                return "blocked", None

        # another motion whose final destination is dst and arrives AFTER us
        def _final_dest(m: Motion) -> Position:
            return m.remaining_path[-1] if m.remaining_path else m.destination

        later_at_final = [
            m for m in self._active_motions
            if m.piece is not motion.piece
            and m.piece.state != PieceState.CAPTURED
            and _final_dest(m) == dst
            and m.arrival_time_at(_final_dest(m)) > self._current_time_ms
        ]
        later_enemy   = next((m for m in later_at_final if m.piece.color != motion.piece.color), None)
        later_friendly = next((m for m in later_at_final if m.piece.color == motion.piece.color), None)

        if later_enemy is not None:
            # we arrive first; enemy will capture us here later
            board.move_piece(motion.piece.position, dst)
            motion.piece.state = PieceState.IDLE
            self._promote_if_needed(board, motion.piece)
            motion._captured = None
            self._start_long_rest(motion.piece)
            return "arrived", None

        if later_friendly is not None:
            # friendly heading to same final dest later — we are blocked
            motion.piece.state = PieceState.IDLE
            self._start_long_rest(motion.piece)
            return "blocked", None

        # enemy occupant — capture
        if occupant is not None and occupant.color != motion.piece.color:
            occupant.state = PieceState.CAPTURED
            board.remove_piece(dst)
            board.move_piece(motion.piece.position, dst)
            motion.piece.state = PieceState.IDLE
            self._promote_if_needed(board, motion.piece)
            motion._captured = occupant
            self._start_long_rest(motion.piece)
            return "arrived", None

        # friendly occupant — blocked
        if occupant is not None and occupant.color == motion.piece.color:
            motion.piece.state = PieceState.IDLE
            self._start_long_rest(motion.piece)
            return "blocked", None

        # empty final cell
        board.move_piece(motion.piece.position, dst)
        motion.piece.state = PieceState.IDLE
        self._promote_if_needed(board, motion.piece)
        motion._captured = None
        self._start_long_rest(motion.piece)
        return "arrived", None

    def _make_next(self, motion: Motion) -> Motion:
        next_dest = motion.remaining_path[0]
        remaining = motion.remaining_path[1:]
        excess = motion.elapsed_ms - MS_PER_CELL
        new_start = self._current_time_ms - excess
        return Motion(
            piece=motion.piece,
            source=motion.destination,
            destination=next_dest,
            remaining_path=remaining,
            elapsed_ms=excess,
            start_time_ms=new_start,
        )

    def _advance_jumps(self, board, ms: int) -> List[ArrivalEvent]:
        events = []
        still_jumping = []
        for jump in self._active_jumps:
            jump.elapsed_ms += ms
            if jump.is_complete():
                occupant = board.get_piece(jump.position)
                if occupant is not None and occupant.color != jump.piece.color:
                    occupant.state = PieceState.CAPTURED
                    board.remove_piece(jump.position)
                self._start_short_rest(jump.piece)
                events.append(ArrivalEvent(jump.piece, jump.position, None))
            else:
                still_jumping.append(jump)
        self._active_jumps = still_jumping
        return events

    def _promote_if_needed(self, board, piece: Piece) -> None:
        if piece.kind != PieceKind.PAWN:
            return
        promotion_row = 0 if piece.color.value == 'w' else board.rows - 1
        if piece.position.row == promotion_row:
            piece.kind = PieceKind.QUEEN

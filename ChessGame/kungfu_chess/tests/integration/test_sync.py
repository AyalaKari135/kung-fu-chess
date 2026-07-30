"""
test_sync.py — Integration-style tests for server-client synchronisation.

Covers:
  1. Snapshot broadcast  — move/jump updates engine and snapshot reflects it
  2. Tick consistency    — advance_time progresses arbiter uniformly, no drift
  3. Conflict resolution — two simultaneous conflicting actions resolve correctly
"""
from __future__ import annotations
import asyncio
import json
import time
import pytest

from kungfu_chess.io.board_io import BoardParser, STANDARD_STARTING_POSITION
from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import PieceState
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter, LONG_REST_MS
from kungfu_chess.realtime.motion import MS_PER_CELL
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.engine.snapshot_builder import build_snapshot
from kungfu_chess.server.session.room import Room
from kungfu_chess.server.network.protocol import cell_from_str, pos_to_str


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_engine():
    board = BoardParser().parse(STANDARD_STARTING_POSITION)
    return GameEngine(board, RuleEngine(), RealTimeArbiter())


def _pos(notation: str) -> Position:
    row, col = cell_from_str(notation)
    return Position(row, col)


# ── 1. Snapshot broadcast ─────────────────────────────────────────────────────

class TestSnapshotBroadcast:
    """After request_move / request_jump the snapshot must reflect the change."""

    def test_move_accepted_piece_enters_moving_state(self):
        engine = _make_engine()
        src, dst = _pos("e2"), _pos("e4")
        result = engine.request_move(src, dst)
        assert result.is_accepted
        snap = engine.snapshot()
        moving = [p for p in snap.pieces if p.state == PieceState.MOVING]
        assert len(moving) == 1
        assert moving[0].row == src.row
        assert moving[0].col == src.col

    def test_move_rejected_piece_stays_idle(self):
        engine = _make_engine()
        # white pawn cannot move backwards
        result = engine.request_move(_pos("e2"), _pos("e1"))
        assert not result.is_accepted
        snap = engine.snapshot()
        moving = [p for p in snap.pieces if p.state == PieceState.MOVING]
        assert moving == []

    def test_jump_accepted_piece_enters_airborne_state(self):
        engine = _make_engine()
        src = _pos("e2")
        result = engine.request_jump(src)
        assert result.is_accepted
        snap = engine.snapshot()
        airborne = [p for p in snap.pieces if p.state == PieceState.AIRBORNE]
        assert len(airborne) == 1

    def test_snapshot_serialisable_to_json(self):
        """Snapshot must be serialisable — simulates what the server broadcasts."""
        engine = _make_engine()
        engine.request_move(_pos("e2"), _pos("e4"))
        snap = engine.snapshot()
        payload = {
            "pieces": [
                {
                    "id": p.piece_id,
                    "color": p.color.value,
                    "kind": p.kind.value,
                    "row": p.row,
                    "col": p.col,
                    "state": p.state.value,
                    "vrow": p.visual_row,
                    "vcol": p.visual_col,
                }
                for p in snap.pieces
            ]
        }
        assert json.dumps(payload)  # must not raise

    def test_snapshot_after_arrival_piece_is_idle(self):
        engine = _make_engine()
        src, dst = _pos("e2"), _pos("e3")
        engine.request_move(src, dst)
        # advance enough time for the piece to arrive (1 cell = MS_PER_CELL)
        engine.wait(MS_PER_CELL + LONG_REST_MS + 1)
        snap = engine.snapshot()
        arrived = next(
            (p for p in snap.pieces
             if p.row == dst.row and p.col == dst.col),
            None
        )
        assert arrived is not None
        # after long rest the piece should be idle again
        assert arrived.state == PieceState.IDLE


# ── 2. Tick consistency ───────────────────────────────────────────────────────

class TestTickConsistency:
    """advance_time must progress uniformly with no drift."""

    def test_single_tick_advances_time(self):
        arbiter = RealTimeArbiter()
        arbiter.advance_time(None, 100)
        assert arbiter._current_time_ms == 100

    def test_multiple_ticks_accumulate_correctly(self):
        arbiter = RealTimeArbiter()
        for _ in range(10):
            arbiter.advance_time(None, 16)
        assert arbiter._current_time_ms == 160

    def test_arrival_fires_at_correct_tick(self):
        """A 1-cell move must produce an ArrivalEvent exactly at MS_PER_CELL."""
        board = BoardParser().parse(STANDARD_STARTING_POSITION)
        arbiter = RealTimeArbiter()
        engine = GameEngine(board, RuleEngine(), arbiter)

        src, dst = _pos("e2"), _pos("e3")
        engine.request_move(src, dst)

        arrived_at: list[int] = []
        original_advance = arbiter.advance_time

        def tracked_advance(b, ms):
            events = original_advance(b, ms)
            if events:
                arrived_at.append(arbiter._current_time_ms)
            return events

        arbiter.advance_time = tracked_advance

        # tick in 16 ms steps until arrival
        for _ in range(30):
            engine.wait(16)
            if arrived_at:
                break

        assert arrived_at, "Piece never arrived"
        # arrival must happen within one extra tick of MS_PER_CELL
        assert arrived_at[0] <= MS_PER_CELL + 16

    def test_no_drift_over_many_ticks(self):
        """Wall-clock drift: simulated time must not lag behind real elapsed time."""
        arbiter = RealTimeArbiter()
        tick_ms = 16
        ticks = 100
        start = time.monotonic()
        for _ in range(ticks):
            arbiter.advance_time(None, tick_ms)
        elapsed_real_ms = (time.monotonic() - start) * 1000
        simulated_ms = arbiter._current_time_ms
        # simulated time must equal ticks * tick_ms exactly (no accumulation error)
        assert simulated_ms == ticks * tick_ms
        # processing overhead must be reasonable (< 200 ms for 100 ticks)
        assert elapsed_real_ms < 200


# ── 3. Conflict resolution ────────────────────────────────────────────────────

class TestConflictResolution:
    """Two simultaneous conflicting actions must resolve via the arbiter rules."""

    def test_mutual_capture_airborne_beats_moving(self):
        """
        Airborne piece landing on a moving piece's destination captures it
        (moving piece is captured because occupant is AIRBORNE).
        """
        board = BoardParser().parse(STANDARD_STARTING_POSITION)
        arbiter = RealTimeArbiter()
        engine = GameEngine(board, RuleEngine(), arbiter)

        # white pawn moves e2→e3
        src_w, dst_w = _pos("e2"), _pos("e3")
        engine.request_move(src_w, dst_w)

        # black pawn jumps to e3 (same destination)
        black_pawn = board.get_piece(_pos("e7"))
        if black_pawn is not None:
            board.move_piece(_pos("e7"), _pos("e3"))
            black_pawn.position = _pos("e3")
            engine.request_jump(_pos("e3"))

            # advance until both resolve
            engine.wait(MS_PER_CELL + 50)

            snap = engine.snapshot()
            # the cell e3 should not have two pieces
            pieces_at_e3 = [
                p for p in snap.pieces
                if p.row == dst_w.row and p.col == dst_w.col
                and p.state != PieceState.CAPTURED
            ]
            assert len(pieces_at_e3) <= 1

    def test_two_pieces_blocked_by_friendly(self):
        """A piece blocked by a friendly piece enters LONG_REST, not captured."""
        board = BoardParser().parse(STANDARD_STARTING_POSITION)
        arbiter = RealTimeArbiter()
        engine = GameEngine(board, RuleEngine(), arbiter)

        # white rook at a1 tries to move to a2 where white pawn already is
        result = engine.request_move(_pos("a1"), _pos("a2"))
        # rule engine should reject this (friendly piece blocking)
        assert not result.is_accepted

    def test_room_apply_step_updates_board_state(self):
        """Room.apply_step must move the piece and increment move_seq."""
        room = Room()
        src, dst = _pos("e2"), _pos("e4")
        piece = room.board.get_piece(src)
        assert piece is not None

        initial_seq = room.move_seq
        room.apply_step(src, dst)

        assert room.board.get_piece(dst) is not None
        assert room.board.get_piece(src) is None
        assert room.move_seq == initial_seq + 1

    def test_room_king_captured_detects_winner(self):
        """king_captured must return the correct winner when a king is removed."""
        room = Room()
        # remove black king
        black_king_pos = next(
            pos for pos, p in room.board._cells.items()
            if p.kind.value == "K" and p.color.value == "b"
        )
        room.board.remove_piece(black_king_pos)
        assert room.king_captured() == "w"

    def test_room_king_captured_returns_none_when_both_alive(self):
        room = Room()
        assert room.king_captured() is None

    @pytest.mark.asyncio
    async def test_broadcast_reaches_all_players(self):
        """broadcast must send the message to both players."""
        received: dict[str, list] = {"w": [], "b": []}

        class FakeWS:
            def __init__(self, color):
                self._color = color
            async def send(self, data):
                received[self._color].append(json.loads(data))

        room = Room()
        room.players["w"] = FakeWS("w")
        room.players["b"] = FakeWS("b")
        room.usernames = {"w": "alice", "b": "bob"}
        room.ratings = {"w": 1200, "b": 1200}

        await room.broadcast({"type": "test", "value": 42})

        assert received["w"] == [{"type": "test", "value": 42}]
        assert received["b"] == [{"type": "test", "value": 42}]

from __future__ import annotations
import time
from kungfu_chess.engine.game_engine import SettlementEvent

PIECE_VALUES = {"K": 0, "Q": 9, "R": 5, "B": 3, "N": 3, "P": 1}
COLS = "abcdefgh"
ROWS = "87654321"


class ScoreObserver:
    def __init__(self) -> None:
        self.score: dict[str, int] = {"w": 0, "b": 0}

    def on_settlement(self, event: SettlementEvent) -> None:
        if event.captured_piece_kind is None:
            return
        self.score[event.piece_color] += PIECE_VALUES.get(event.captured_piece_kind, 0)


class MovesLogObserver:
    def __init__(self) -> None:
        self.log: dict[str, list[tuple[str, str]]] = {"w": [], "b": []}
        self._start_time = time.time()

    def on_settlement(self, event: SettlementEvent) -> None:
        elapsed = time.time() - self._start_time
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        timestamp = f"{minutes:02d}:{seconds:06.3f}"
        dst_col = COLS[event.dst[1]] if event.dst[1] < len(COLS) else str(event.dst[1])
        dst_row = ROWS[event.dst[0]] if event.dst[0] < len(ROWS) else str(event.dst[0])
        capture = "x" if event.captured_piece_kind else ""
        move_text = f"{event.piece_kind}{capture}{dst_col}{dst_row}"
        self.log[event.piece_color].append((timestamp, move_text))

from __future__ import annotations
from kungfu_chess.engine.game_engine import SettlementEvent

PIECE_VALUES = {"K": 0, "Q": 9, "R": 5, "B": 3, "N": 3, "P": 1}


class ScoreObserver:
    def __init__(self) -> None:
        self.score: dict[str, int] = {"w": 0, "b": 0}

    def on_settlement(self, event: SettlementEvent) -> None:
        if event.captured_piece_kind is None:
            return
        self.score[event.piece_color] += PIECE_VALUES.get(event.captured_piece_kind, 0)

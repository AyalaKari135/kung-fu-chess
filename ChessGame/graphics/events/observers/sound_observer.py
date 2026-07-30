from __future__ import annotations
import threading
import winsound
from kungfu_chess.engine.game_engine import SettlementEvent


def _beep(freq: int, duration: int) -> None:
    threading.Thread(target=winsound.Beep, args=(freq, duration), daemon=True).start()


class SoundObserver:
    def on_game_start(self) -> None:
        _beep(523, 120)  # C5
        _beep(659, 120)  # E5
        _beep(784, 180)  # G5

    def on_settlement(self, event: SettlementEvent) -> None:
        if event.captured_piece_kind:
            _beep(300, 100)  # capture — thud
        else:
            _beep(660, 80)   # move — click

    def on_game_over(self, winner: str, my_color: str = "") -> None:
        i_won = (winner == my_color) if my_color else (winner == "w")
        if i_won:
            freqs = [523, 659, 784, 1047]  # C E G C — victory
        else:
            freqs = [392, 349, 330, 262]   # G F E C — defeat
        def _play():
            for f in freqs:
                winsound.Beep(f, 150)
        threading.Thread(target=_play, daemon=True).start()

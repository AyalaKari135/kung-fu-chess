from __future__ import annotations
import threading
import winsound
from kungfu_chess.engine.game_engine import SettlementEvent


def _beep(freq: int, duration: int) -> None:
    threading.Thread(target=winsound.Beep, args=(freq, duration), daemon=True).start()


class SoundObserver:
    def on_game_start(self) -> None:
        _beep(523, 120)
        _beep(659, 120)
        _beep(784, 180)

    def on_settlement(self, event: SettlementEvent) -> None:
        if event.captured_piece_kind:
            _beep(300, 100)
        else:
            _beep(660, 80)

    def on_game_over(self, winner: str, my_color: str = "") -> None:
        i_won = (winner == my_color) if my_color else (winner == "w")
        freqs = [523, 659, 784, 1047] if i_won else [392, 349, 330, 262]
        threading.Thread(target=lambda: [winsound.Beep(f, 150) for f in freqs], daemon=True).start()

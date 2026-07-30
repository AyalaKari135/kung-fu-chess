"""
app.py — GUI client entry point.
Run with: python -m kungfu_chess.app
"""
import pathlib
import logging
import sys
import time

_root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("client.log", encoding="utf-8"),
        logging.StreamHandler(),
    ]
)

from kungfu_chess.io.board_parser import BoardParser
from kungfu_chess.io.standard_setup import STANDARD_STARTING_POSITION
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine, SettlementEvent
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.client.ws_client import NetworkClient
from kungfu_chess.client.network_controller import NetworkController
from kungfu_chess.client.game_engine_proxy import GameEngineProxy
from kungfu_chess.ui.assets.asset_loader import AssetLoader
from kungfu_chess.ui.renderer import GameLoop
from kungfu_chess.server.bus.event_bus import EventBus
from kungfu_chess.ui.game_stats_tracker import ScoreObserver, MovesLogObserver
from kungfu_chess.ui.sound_observer import SoundObserver
from login_window import LoginWindow

_root_dir = pathlib.Path(__file__).parent.parent
PIECES_DIR = _root_dir / "pieces_mine"
BOARD_IMG  = _root_dir / "board.png"


def main():
    import tkinter as tk

    # ── Step 1: Login ────────────────────────────────────────────────
    win = LoginWindow()
    win._root = tk.Tk()
    win._root.title("KungFu Chess")
    win._root.resizable(False, False)
    win._root.configure(bg="#1e1e2e")
    win._root.geometry("380x420")
    win._root.eval("tk::PlaceWindow . center")
    win._show_login_screen()
    win._root.mainloop()

    if win.result is None:
        return
    username, password = win.result

    # ── Step 2: Connect + login ──────────────────────────────────────
    net = NetworkClient(username, password)
    net.start()
    if not net.wait_login(timeout=10):
        print("Could not connect or login failed.")
        return

    # ── Step 3: Play screen ──────────────────────────────────────────
    play_root = tk.Tk()
    play_root.title("KungFu Chess")
    play_root.resizable(False, False)
    play_root.configure(bg="#1e1e2e")
    play_root.geometry("380x420")
    play_root.eval("tk::PlaceWindow . center")

    play_win = LoginWindow()
    play_win._root = play_root
    play_win._status2 = tk.Label(play_root)
    play_win.show_play_screen(username, net.rating, net.registered)

    def on_play():
        play_win._play_btn.config(state="disabled", text="Searching...")
        play_win._status2.config(text="Looking for opponent (ELO ±100)...", fg="#aaaaaa")
        play_root.update()
        net.send_play()

    play_win._play_btn.config(command=on_play)
    play_win.on_create_cb = net.send_create_room
    play_win.on_join_cb = net.send_join_room

    def poll():
        if net._started.is_set() or net._room_joined.is_set():
            play_root.destroy()
        elif net._room_created.is_set():
            play_win._status2.config(
                text=f"Room ID: {net.room_id}  — Waiting for opponent...", fg="#98c379")
            play_root.after(100, poll)
        elif net._no_match.is_set():
            play_win._status2.config(text="Could not find an opponent. Try again.", fg="#e06c75")
            play_win._play_btn.config(state="normal", text="▶  Play")
            net._no_match.clear()
            play_root.after(100, poll)
        else:
            play_root.after(100, poll)

    play_root.after(100, poll)
    play_root.mainloop()

    if not net._started.is_set() and not net._room_joined.is_set():
        return

    # ── Step 4: Build engine + graphics ─────────────────────────────
    is_observer = getattr(net, "room_color", None) == "viewer"
    board      = BoardParser().parse(STANDARD_STARTING_POSITION)
    engine     = GameEngine(board, RuleEngine(), RealTimeArbiter())
    controller = NetworkController(BoardMapper(), engine, net)

    assets = AssetLoader(PIECES_DIR, BOARD_IMG)
    assets.load(board_cols=board.cols)

    bus       = EventBus()
    score_obs = ScoreObserver()
    moves_obs = MovesLogObserver()
    sound_obs = SoundObserver()
    bus.subscribe(SettlementEvent, score_obs.on_settlement)
    bus.subscribe(SettlementEvent, moves_obs.on_settlement)
    bus.subscribe(SettlementEvent, sound_obs.on_settlement)
    engine.add_observer(lambda e: bus.publish(e))
    sound_obs.on_game_start()

    game_loop = GameLoop(engine, controller, assets, score_obs, moves_obs,
                         observer=is_observer,
                         black_name=net.black_name, white_name=net.white_name,
                         room_id=net.room_id)

    # ── Step 5: Wire proxy ───────────────────────────────────────────
    engine._countdown = None
    engine._game_start_at = time.time()
    proxy = GameEngineProxy(engine, net, sound_obs)
    original_wait = engine.wait

    def wait_with_proxy(ms: int) -> None:
        original_wait(ms)
        proxy.process()

    engine.wait = wait_with_proxy
    game_loop.run()


if __name__ == "__main__":
    main()

import pathlib
from kungfu_chess.io.board_io import BoardParser
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine, SettlementEvent
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller
from graphics.core.asset_loader import AssetLoader
from graphics.loop.game_loop import GameLoop
from graphics.events.event_bus import EventBus
from graphics.events.observers.score_observer import ScoreObserver
from graphics.events.observers.moves_log_observer import MovesLogObserver

PIECES_DIR = pathlib.Path("pieces_mine")
BOARD_IMG  = pathlib.Path("repo/CTD26/board.png")

DEFAULT_BOARD = """\
bR bN bB bQ bK bB bN bR
bP bP bP bP bP bP bP bP
.  .  .  .  .  .  .  .
.  .  .  .  .  .  .  .
.  .  .  .  .  .  .  .
.  .  .  .  .  .  .  .
wP wP wP wP wP wP wP wP
wR wN wB wQ wK wB wN wR
"""


def main() -> None:
    board = BoardParser().parse(DEFAULT_BOARD)

    assets = AssetLoader(PIECES_DIR, BOARD_IMG)
    assets.load(board_cols=board.cols)

    engine     = GameEngine(board, RuleEngine(), RealTimeArbiter())
    controller = Controller(BoardMapper(), engine)

    # Events
    bus          = EventBus()
    score_obs    = ScoreObserver()
    moves_obs    = MovesLogObserver()
    bus.subscribe(SettlementEvent, score_obs.on_settlement)
    bus.subscribe(SettlementEvent, moves_obs.on_settlement)
    engine.add_observer(lambda e: bus.publish(e))

    GameLoop(engine, controller, assets, score_obs, moves_obs).run()


if __name__ == "__main__":
    main()

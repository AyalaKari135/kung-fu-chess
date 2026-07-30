# backward-compat shim — import from the split modules instead
from kungfu_chess.io.board_parser import BoardParser
from kungfu_chess.io.board_printer import BoardPrinter
from kungfu_chess.io.standard_setup import STANDARD_STARTING_POSITION

__all__ = ["BoardParser", "BoardPrinter", "STANDARD_STARTING_POSITION"]

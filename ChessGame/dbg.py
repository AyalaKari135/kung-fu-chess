from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine

def make_piece(color, kind, row, col):
    return Piece(f'{color.value}{kind.value}', color, kind, Position(row, col))

white_rook = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
black_rook = make_piece(PieceColor.BLACK, PieceKind.ROOK, 0, 7)
board = Board(8, 8)
board.add_piece(white_rook)
board.add_piece(black_rook)
engine = GameEngine(board, RuleEngine(), RealTimeArbiter())

engine.request_move(Position(0, 0), Position(0, 4))
engine.request_move(Position(0, 7), Position(0, 2))

engine.wait(8000)
print(f'wR={white_rook.position}/{white_rook.state.value}')
print(f'bR={black_rook.position}/{black_rook.state.value}')

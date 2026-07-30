from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind, PieceState
from kungfu_chess.model.board import Board
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.engine.game_engine import GameEngine

def make_piece(color, kind, row, col):
    return Piece(f'{color.value}{kind.value}', color, kind, Position(row, col))

print("=== test_earlier_arrival_is_captured_by_later ===")
wR = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
bR = make_piece(PieceColor.BLACK, PieceKind.ROOK, 0, 7)
board = Board(8, 8); board.add_piece(wR); board.add_piece(bR)
engine = GameEngine(board, RuleEngine(), RealTimeArbiter())
engine.request_move(Position(0,0), Position(0,6))
engine.request_move(Position(0,7), Position(0,3))
for t in range(1, 9):
    engine.wait(1000)
    print(f't={t*1000}: wR={wR.state.value}@{wR.position} bR={bR.state.value}@{bR.position}')

print()
print("=== test_friendly non_intersecting ===")
wR2 = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
wB2 = make_piece(PieceColor.WHITE, PieceKind.BISHOP, 3, 3)
board2 = Board(8, 8); board2.add_piece(wR2); board2.add_piece(wB2)
engine2 = GameEngine(board2, RuleEngine(), RealTimeArbiter())
engine2.request_move(Position(0,0), Position(0,3))
engine2.request_move(Position(3,3), Position(0,0))
for t in range(1, 6):
    engine2.wait(1000)
    print(f't={t*1000}: wR={wR2.state.value}@{wR2.position} wB={wB2.state.value}@{wB2.position}')

print()
print("=== test_later_friendly_gets_stuck ===")
wR3 = make_piece(PieceColor.WHITE, PieceKind.ROOK, 0, 0)
wQ3 = make_piece(PieceColor.WHITE, PieceKind.QUEEN, 7, 4)
board3 = Board(8, 8); board3.add_piece(wR3); board3.add_piece(wQ3)
engine3 = GameEngine(board3, RuleEngine(), RealTimeArbiter())
engine3.request_move(Position(0,0), Position(0,7))
engine3.request_move(Position(7,4), Position(0,4))
for t in range(1, 11):
    engine3.wait(1000)
    print(f't={t*1000}: wR={wR3.state.value}@{wR3.position} wQ={wQ3.state.value}@{wQ3.position}')

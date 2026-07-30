from kungfu_chess.model.board import Board
from kungfu_chess.model.game_state import GameSnapshot, PieceSnapshot


def build_snapshot(board: Board, arbiter, selected_cell=None,
                   countdown=None, game_start_at=None, game_over=False) -> GameSnapshot:
    pieces = []
    for p in board._cells.values():
        visual = arbiter.get_visual_position(p.piece_id, arbiter._current_time_ms)
        if visual is not None:
            vrow, vcol = visual
        else:
            vrow, vcol = float(p.position.row), float(p.position.col)
        rf = arbiter.get_rest_fraction(p.piece_id)
        pieces.append(PieceSnapshot(
            p.piece_id, p.color, p.kind,
            p.position.row, p.position.col,
            p.state, vrow, vcol, rf
        ))
    return GameSnapshot(
        board.rows, board.cols, tuple(pieces),
        selected_cell, game_over, countdown, game_start_at,
    )

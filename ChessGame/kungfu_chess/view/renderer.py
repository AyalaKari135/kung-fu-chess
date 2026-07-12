from kungfu_chess.model.game_state import GameSnapshot
from kungfu_chess.model.piece import PieceState
from kungfu_chess.input.board_mapper import CELL_SIZE

PIECE_SYMBOLS = {
    ('w', 'K'): '♔', ('w', 'Q'): '♕', ('w', 'R'): '♖',
    ('w', 'B'): '♗', ('w', 'N'): '♘', ('w', 'P'): '♙',
    ('b', 'K'): '♚', ('b', 'Q'): '♛', ('b', 'R'): '♜',
    ('b', 'B'): '♝', ('b', 'N'): '♞', ('b', 'P'): '♟',
}


class Renderer:
    def __init__(self, image_view):
        self._view = image_view

    def render(self, snapshot: GameSnapshot) -> None:
        self._draw_grid(snapshot)
        self._draw_pieces(snapshot)
        if snapshot.game_over:
            self._view.draw_text("Game Over", snapshot.board_cols * CELL_SIZE // 2,
                                 snapshot.board_rows * CELL_SIZE // 2)

    def _draw_grid(self, snapshot: GameSnapshot) -> None:
        for row in range(snapshot.board_rows):
            for col in range(snapshot.board_cols):
                light = (row + col) % 2 == 0
                color = (240, 217, 181) if light else (181, 136, 99)
                x = col * CELL_SIZE
                y = row * CELL_SIZE
                self._view.draw_rect(x, y, CELL_SIZE, CELL_SIZE, color)
                if snapshot.selected_cell and snapshot.selected_cell == (row, col):
                    self._view.draw_rect(x, y, CELL_SIZE, CELL_SIZE, (100, 200, 100))

    def _draw_pieces(self, snapshot: GameSnapshot) -> None:
        for piece in snapshot.pieces:
            if piece.state == PieceState.CAPTURED:
                continue
            px = piece.col * CELL_SIZE + CELL_SIZE // 2
            py = piece.row * CELL_SIZE + CELL_SIZE // 2
            symbol = PIECE_SYMBOLS.get((piece.color.value, piece.kind.value), '?')
            self._view.draw_text(symbol, px, py)

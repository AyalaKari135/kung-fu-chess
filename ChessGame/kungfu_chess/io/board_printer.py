from kungfu_chess.model.position import Position
from kungfu_chess.model.board import Board

EMPTY_CELL = '.'


class BoardPrinter:
    def print(self, board: Board) -> str:
        rows = []
        for row in range(board.rows):
            cells = []
            for col in range(board.cols):
                piece = board.get_piece(Position(row, col))
                cells.append(str(piece) if piece else EMPTY_CELL)
            rows.append(' '.join(cells))
        return '\n'.join(rows)

from kungfu_chess.model.position import Position
from kungfu_chess.model.piece import Piece, PieceColor, PieceKind
from kungfu_chess.model.board import Board

EMPTY_CELL = '.'
VALID_COLORS = {c.value: c for c in PieceColor}
VALID_KINDS = {k.value: k for k in PieceKind}


# Parses a textual board description into a Board object.
class BoardParser:

    # Converts multi-line board text into a populated Board.
    # Raises ValueError with "ERROR ROW_WIDTH_MISMATCH" or "ERROR UNKNOWN_TOKEN" on bad input.
    def parse(self, text: str) -> Board:
        rows = [row.split() for row in text.strip().split('\n') if row.strip()]
        if not rows:
            raise ValueError("Empty board")
        width = len(rows[0])
        for row in rows:
            if len(row) != width:
                raise ValueError("ERROR ROW_WIDTH_MISMATCH")
        board = Board(len(rows), width)
        piece_counter = 0
        for row_index, row in enumerate(rows):
            for col_index, token in enumerate(row):
                if token == EMPTY_CELL:
                    continue
                if len(token) != 2 or token[0] not in VALID_COLORS or token[1] not in VALID_KINDS:
                    raise ValueError("ERROR UNKNOWN_TOKEN")
                color = VALID_COLORS[token[0]]
                kind = VALID_KINDS[token[1]]
                position = Position(row_index, col_index)
                piece = Piece(f"piece_{piece_counter}", color, kind, position)
                piece_counter += 1
                board.add_piece(piece)
        return board


# Converts a Board's logical occupancy to a human-readable string.
class BoardPrinter:

    # Returns space-separated rows matching the BoardParser input format.
    def print(self, board: Board) -> str:
        rows = []
        for row in range(board.rows):
            cells = []
            for col in range(board.cols):
                piece = board.get_piece(Position(row, col))
                cells.append(str(piece) if piece else EMPTY_CELL)
            rows.append(' '.join(cells))
        return '\n'.join(rows)

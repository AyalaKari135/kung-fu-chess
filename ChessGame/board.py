EMPTY_CELL = '.'

class Board:
    def __init__(self, matrix):
        self._matrix = matrix
        self.rows = len(matrix)
        self.cols = len(matrix[0])

    def get_piece(self, row, col): 
        return self._matrix[row][col]

    def is_empty(self, row, col): 
        return self._matrix[row][col] == EMPTY_CELL

    def remove_piece(self, row, col):
        self._matrix[row][col] = EMPTY_CELL

    def get_rows(self):
        return self._matrix
    
    def move_piece(self, start_row, start_col, end_row, end_col, piece):
        self._matrix[end_row][end_col] = piece
        self.remove_piece(start_row, start_col)

    @staticmethod
    def validate(board_text):
        rows = [row.split() for row in board_text.strip().split('\n') if row.strip()]
        if not rows: return None, None
        width = len(rows[0])
        for row in rows:
            if len(row) != width: return None, "ERROR ROW_WIDTH_MISMATCH"
            for token in row:
                if token != EMPTY_CELL and (len(token) != 2 or token[0] not in 'wb' or token[1] not in 'PRNBQK'):
                    return None, "ERROR UNKNOWN_TOKEN"
        return rows, None
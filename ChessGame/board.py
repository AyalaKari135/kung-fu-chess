EMPTY_CELL = '.'

class Board:
    def __init__(self, matrix):
        self._matrix = matrix
        self.rows = len(matrix)
        self.cols = len(matrix[0])

    def get_piece(self, r, c): 
        return self._matrix[r][c]

    def is_empty(self, r, c): 
        return self._matrix[r][c] == EMPTY_CELL

    def remove_piece(self, r, c):
        self._matrix[r][c] = EMPTY_CELL

    def get_rows(self):
        return self._matrix
    
    def move_piece(self, sr, sc, er, ec, piece):
        self._matrix[er][ec] = piece
        self.remove_piece(sr, sc)

    @staticmethod
    def validate(board_text):
        rows = [row.split() for row in board_text.strip().split('\n') if row.strip()]
        if not rows: return None, None
        w = len(rows[0])
        for r in rows:
            if len(r) != w: return None, "ERROR ROW_WIDTH_MISMATCH"
            for t in r:
                if t != EMPTY_CELL and (len(t) != 2 or t[0] not in 'wb' or t[1] not in 'PRNBQK'):
                    return None, "ERROR UNKNOWN_TOKEN"
        return rows, None
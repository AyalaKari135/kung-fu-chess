class PieceStrategy:
    def is_legal(self, start_row, start_col, end_row, end_col, board, moved_pieces, piece_start_row, attacker_color):
        raise NotImplementedError

class PawnStrategy(PieceStrategy):
    def is_legal(self, start_row, start_col, end_row, end_col, board, moved_pieces, piece_start_row, attacker_color):
        direction = -1 if attacker_color == 'w' else 1
        if start_col == end_col and end_row == start_row + direction and board.is_empty(end_row, end_col): 
            return True
        if start_col == end_col and start_row == piece_start_row and (start_row, start_col) not in moved_pieces and end_row == start_row + 2 * direction:
            return board.is_empty(end_row, end_col) and board.is_empty(start_row + direction, start_col)
        if abs(end_col - start_col) == 1 and end_row == start_row + direction and not board.is_empty(end_row, end_col):
            return board.get_piece(end_row, end_col)[0] != attacker_color
        return False

class StraightMovingStrategy(PieceStrategy):
    def __init__(self, directions):
        self.directions = directions

    def is_legal(self, start_row, start_col, end_row, end_col, board, moved_pieces, piece_start_row, attacker_color):
        delta_row, delta_col = end_row - start_row, end_col - start_col
        step_row = 0 if delta_row == 0 else (delta_row // abs(delta_row))
        step_col = 0 if delta_col == 0 else (delta_col // abs(delta_col))
        if (step_row, step_col) not in self.directions:
            return False
        curr_row, curr_col = start_row + step_row, start_col + step_col
        while (curr_row, curr_col) != (end_row, end_col):
            if not board.is_empty(curr_row, curr_col): 
                return False
            curr_row += step_row
            curr_col += step_col
        return board.is_empty(end_row, end_col) or board.get_piece(end_row, end_col)[0] != attacker_color

class RookStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,0), (-1,0), (0,1), (0,-1)])

class BishopStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,1), (1,-1), (-1,1), (-1,-1)])

class QueenStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,0), (-1,0), (0,1), (0,-1), (1,1), (1,-1), (-1,1), (-1,-1)])

class KnightStrategy(PieceStrategy):
    def is_legal(self, start_row, start_col, end_row, end_col, board, moved_pieces, piece_start_row, attacker_color):
        delta_row, delta_col = abs(end_row - start_row), abs(end_col - start_col)
        return ((delta_row == 2 and delta_col == 1) or (delta_row == 1 and delta_col == 2)) and \
               (board.is_empty(end_row, end_col) or board.get_piece(end_row, end_col)[0] != attacker_color)

class KingStrategy(PieceStrategy):
    def is_legal(self, start_row, start_col, end_row, end_col, board, moved_pieces, piece_start_row, attacker_color):
        return abs(end_row - start_row) <= 1 and abs(end_col - start_col) <= 1 and \
               (board.is_empty(end_row, end_col) or board.get_piece(end_row, end_col)[0] != attacker_color)
class PieceStrategy:
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row, attacker_color):
        raise NotImplementedError

class PawnStrategy(PieceStrategy):
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row, attacker_color):
        direction = -1 if attacker_color == 'w' else 1
        # תנועה קדימה
        if sc == ec and er == sr + direction and board.is_empty(er, ec): 
            return True
        # תנועה ראשונית כפולה
        if sc == ec and sr == start_row and (sr, sc) not in moved_pieces and er == sr + 2 * direction:
            return board.is_empty(er, ec) and board.is_empty(sr + direction, sc)
        # אכילה באלכסון
        if abs(ec - sc) == 1 and er == sr + direction and not board.is_empty(er, ec):
            return board.get_piece(er, ec)[0] != attacker_color
        return False

class StraightMovingStrategy(PieceStrategy):
    def __init__(self, directions):
        self.directions = directions

    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row, attacker_color):
        dr, dc = er - sr, ec - sc
        # חישוב צעד יחיד לכל כיוון
        step_r = 0 if dr == 0 else (dr // abs(dr))
        step_c = 0 if dc == 0 else (dc // abs(dc))
        
        # בדיקה האם הכיוון המבוקש קיים בסט הכיוונים של הכלי
        if (step_r, step_c) not in self.directions:
            return False
        
        # מעבר לאורך המסלול לוודא שאין כלים בדרך
        curr_r, curr_c = sr + step_r, sc + step_c
        while (curr_r, curr_c) != (er, ec):
            if not board.is_empty(curr_r, curr_c): 
                return False
            curr_r += step_r
            curr_c += step_c
            
        # בדיקת המשבצת האחרונה (ריק או אכילה של צבע שונה)
        return board.is_empty(er, ec) or board.get_piece(er, ec)[0] != attacker_color

class RookStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,0), (-1,0), (0,1), (0,-1)])

class BishopStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,1), (1,-1), (-1,1), (-1,-1)])

class QueenStrategy(StraightMovingStrategy):
    def __init__(self): super().__init__([(1,0), (-1,0), (0,1), (0,-1), (1,1), (1,-1), (-1,1), (-1,-1)])

class KnightStrategy(PieceStrategy):
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row, attacker_color):
        dr, dc = abs(er - sr), abs(ec - sc)
        # בדיקת תנועה "L" ובדיקת תקינות משבצת יעד
        return ((dr == 2 and dc == 1) or (dr == 1 and dc == 2)) and \
               (board.is_empty(er, ec) or board.get_piece(er, ec)[0] != attacker_color)

class KingStrategy(PieceStrategy):
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row, attacker_color):
        # בדיקת תנועה בטווח משבצת אחת ובדיקת תקינות משבצת יעד
        return abs(er - sr) <= 1 and abs(ec - sc) <= 1 and \
               (board.is_empty(er, ec) or board.get_piece(er, ec)[0] != attacker_color)
class PieceStrategy:
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row):
        raise NotImplementedError

class PawnStrategy(PieceStrategy):
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row):
        color = board.get_piece(sr, sc)[0]
        direction = -1 if color == 'w' else 1
        
        if sc == ec and er == sr + direction and board.is_empty(er, ec):
            return True
            
        if sc == ec and sr == start_row and (sr, sc) not in moved_pieces and er == sr + 2 * direction:
            return board.is_empty(er, ec) and board.is_empty(sr + direction, sc)
            
        if abs(ec - sc) == 1 and er == sr + direction and not board.is_empty(er, ec):
            return board.get_piece(er, ec)[0] != color
            
        return False

class BaseMovingStrategy(PieceStrategy):
    def is_legal(self, sr, sc, er, ec, board, moved_pieces, start_row):
        dr, dc = abs(er - sr), abs(ec - sc)
        piece = board.get_piece(sr, sc)[1]
        if piece == 'N': return (dr == 2 and dc == 1) or (dr == 1 and dc == 2)
        if piece == 'K': return dr <= 1 and dc <= 1
        if piece == 'R' and not (sr == er or sc == ec): return False
        if piece == 'B' and not (dr == dc): return False
        if piece == 'Q' and not (sr == er or sc == ec or dr == dc): return False
        
        step_r = 0 if sr == er else (1 if er > sr else -1)
        step_c = 0 if sc == ec else (1 if ec > sc else -1)
        curr_r, curr_c = sr + step_r, sc + step_c
        
        while (curr_r, curr_c) != (er, ec):
            if not board.is_empty(curr_r, curr_c): return False
            curr_r += step_r
            curr_c += step_c
        return board.is_empty(er, ec) or board.get_piece(er, ec)[0] != board.get_piece(sr, sc)[0]
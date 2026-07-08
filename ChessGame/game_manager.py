import heapq, itertools
from board import Board
from piece import PawnStrategy, BaseMovingStrategy

class AirborneManager:
    def __init__(self):
        self.airborne_pieces = {}
    def add(self, r, c, piece): self.airborne_pieces[(r, c)] = piece
    def is_airborne(self, r, c): return (r, c) in self.airborne_pieces
    def remove(self, r, c): 
        if (r, c) in self.airborne_pieces: del self.airborne_pieces[(r, c)]
    def get_piece(self, r, c): return self.airborne_pieces.get((r, c))

class GameManager:
    def __init__(self, matrix):
        self.board = Board(matrix)
        self.airborne = AirborneManager()
        self.selected = None
        self.current_time = 0
        self.active_moves = []
        self.move_counter = itertools.count()
        self.moved_pieces = set()
        self.moving_pieces = set()
        self.game_over = False
        self.strategies = {'P': PawnStrategy(), 'R': BaseMovingStrategy(), 'B': BaseMovingStrategy(), 
                           'Q': BaseMovingStrategy(), 'K': BaseMovingStrategy(), 'N': BaseMovingStrategy()}

    def jump(self, x, y):
        c, r = x // 100, y // 100
        if self.game_over or self.board.is_empty(r, c) or (r, c) in self.moving_pieces or self.airborne.is_airborne(r, c): 
            return
        piece = self.board.get_piece(r, c)
        self.airborne.add(r, c, piece)
        heapq.heappush(self.active_moves, (self.current_time + 1000, 0, {'type': 'land', 'pos': (r, c)}))

    def click(self, x, y):
        if self.game_over: return
        c, r = x // 100, y // 100
        if not (0 <= r < self.board.rows and 0 <= c < self.board.cols): return
        if self.moving_pieces: return
        if not self.selected:
            if self.airborne.is_airborne(r, c): return
            if not self.board.is_empty(r, c): self.selected = (r, c)
        else:
            sr, sc = self.selected
            piece_str = self.board.get_piece(sr, sc)
            strat = self.strategies.get(piece_str[1])
            start_row = self.board.rows - 1 if piece_str[0] == 'w' else 0
            if strat and strat.is_legal(sr, sc, r, c, self.board, self.moved_pieces, start_row):
                move = {'piece': piece_str, 'sr': sr, 'sc': sc, 'er': r, 'ec': c}
                heapq.heappush(self.active_moves, (self.current_time + 1000, 1, move))
                self.moving_pieces.add((sr, sc))
            self.selected = None

    def advance_time(self, time):
        if self.game_over: return
        self.current_time += time
        events = []
        while self.active_moves and self.active_moves[0][0] <= self.current_time:
            events.append(heapq.heappop(self.active_moves))
        
        moves = [e for e in events if e[2].get('type') != 'land']
        landings = [e for e in events if e[2].get('type') == 'land']
        
        for _, _, m in moves:
            sr, sc, er, ec = m['sr'], m['sc'], m['er'], m['ec']
            if (sr, sc) in self.moving_pieces: self.moving_pieces.remove((sr, sc))
            
            if self.airborne.is_airborne(er, ec):
                defender = self.airborne.get_piece(er, ec)
                if defender and defender[0] != m['piece'][0]:
                    # כאן התיקון: מחיקה ישירה מהמטריצה
                    self.board.matrix[sr][sc] = '.'
                    continue
            
            target = self.board.get_piece(er, ec)
            if len(target) == 2 and target[1] == 'K': self.game_over = True
            p = m['piece']
            if p[1] == 'P':
                if (p[0] == 'w' and er == 0) or (p[0] == 'b' and er == self.board.rows - 1): p = p[0] + 'Q'
            self.board.move_piece(sr, sc, er, ec, p)
            self.moved_pieces.add((er, ec))
            
        for _, _, m in landings:
            self.airborne.remove(m['pos'][0], m['pos'][1])
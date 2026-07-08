import heapq
from airborne_manager import AirborneManager

class GameManager:
    MOVE_TIME = 1000

    def __init__(self, board, strategies):
        self.board = board
        self.strategies = strategies
        self.airborne = AirborneManager()
        self.selected = None
        self.current_time = 0
        self.active_moves = []
        self.moved_pieces = set()
        self.moving_pieces = set()
        self.game_over = False

    def jump(self, x, y):
        start_col, start_row = x // 100, y // 100
        if self.game_over or self.board.is_empty(start_row, start_col) or (start_row, start_col) in self.moving_pieces or self.airborne.is_airborne(start_row, start_col): 
            return
        piece = self.board.get_piece(start_row, start_col)
        self.airborne.add(start_row, start_col, piece)
        heapq.heappush(self.active_moves, (self.current_time + self.MOVE_TIME, 0, {'type': 'land', 'pos': (start_row, start_col)}))

    def click(self, x, y):
        if self.game_over: return
        start_col, start_row = x // 100, y // 100
        if not (0 <= start_row < self.board.rows and 0 <= start_col < self.board.cols): return
        if self.moving_pieces or (self.selected is None and self.airborne.is_airborne(start_row, start_col)): return 
        
        if not self.selected:
            if not self.board.is_empty(start_row, start_col): self.selected = (start_row, start_col)
        else:
            sr, sc = self.selected
            piece_str = self.board.get_piece(sr, sc)
            attacker_color = piece_str[0]
            strat = self.strategies.get(piece_str[1])
            piece_start_row = self.board.rows - 1 if attacker_color == 'w' else 0
            if strat and strat.is_legal(sr, sc, start_row, start_col, self.board, self.moved_pieces, piece_start_row, attacker_color):
                move = {'piece': piece_str, 'start_row': sr, 'start_col': sc, 'end_row': start_row, 'end_col': start_col}
                heapq.heappush(self.active_moves, (self.current_time + self.MOVE_TIME, 1, move))
                self.moving_pieces.add((sr, sc))
            self.selected = None

    def _is_trap_triggered(self, er, ec, attacker_piece):
        if self.airborne.is_airborne(er, ec):
            defender = self.airborne.get_piece(er, ec)
            return defender and defender[0] != attacker_piece[0]
        return False

    def advance_time(self, time):
        if self.game_over: return
        self.current_time += time
        events = []
        while self.active_moves and self.active_moves[0][0] <= self.current_time:
            events.append(heapq.heappop(self.active_moves))
        
        moves = [e for e in events if e[2].get('type') != 'land']
        landings = [e for e in events if e[2].get('type') == 'land']
        
        for _, _, m in moves:
            start_row, start_col, end_row, end_col = m['start_row'], m['start_col'], m['end_row'], m['end_col']
            if (start_row, start_col) in self.moving_pieces: self.moving_pieces.remove((start_row, start_col))
            
            if self._is_trap_triggered(end_row, end_col, m['piece']):
                self.board.remove_piece(start_row, start_col)
                continue
            
            target = self.board.get_piece(end_row, end_col)
            if len(target) == 2 and target[1] == 'K': self.game_over = True
            
            p = m['piece']
            if p[1] == 'P':
                if (p[0] == 'w' and end_row == 0) or (p[0] == 'b' and end_row == self.board.rows - 1): p = p[0] + 'Q'
            
            self.board.move_piece(start_row, start_col, end_row, end_col, p)
            self.moved_pieces.add((end_row, end_col))
            
        for _, _, m in landings:
            self.airborne.remove(m['pos'][0], m['pos'][1])
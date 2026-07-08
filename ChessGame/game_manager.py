import heapq
from dataclasses import dataclass
from airborne_manager import AirborneManager

@dataclass
class Move:
    piece: str
    start_row: int
    start_col: int
    end_row: int
    end_col: int

@dataclass
class Landing:
    row: int
    col: int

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
        heapq.heappush(self.active_moves, (self.current_time + self.MOVE_TIME, 0, Landing(start_row, start_col)))

    def click(self, x, y):
        if self.game_over: return
        start_col, start_row = x // 100, y // 100
        if not (0 <= start_row < self.board.rows and 0 <= start_col < self.board.cols): return
        if self.moving_pieces or (self.selected is None and self.airborne.is_airborne(start_row, start_col)): return 
        
        if not self.selected:
            if not self.board.is_empty(start_row, start_col): self.selected = (start_row, start_col)
        else:
            selected_row, selected_col = self.selected
            piece_str = self.board.get_piece(selected_row, selected_col)
            attacker_color = piece_str[0]
            strategy = self.strategies.get(piece_str[1])
            piece_start_row = self.board.rows - 1 if attacker_color == 'w' else 0
            if strategy and strategy.is_legal(selected_row, selected_col, start_row, start_col, self.board, self.moved_pieces, piece_start_row, attacker_color):
                move = Move(piece_str, selected_row, selected_col, start_row, start_col)
                heapq.heappush(self.active_moves, (self.current_time + self.MOVE_TIME, 1, move))
                self.moving_pieces.add((selected_row, selected_col))
            self.selected = None

    def _is_trap_triggered(self, end_row, end_col, attacker_piece):
        if self.airborne.is_airborne(end_row, end_col):
            defender = self.airborne.get_piece(end_row, end_col)
            return defender and defender[0] != attacker_piece[0]
        return False

    def advance_time(self, time):
        if self.game_over: return
        self.current_time += time
        events = []
        while self.active_moves and self.active_moves[0][0] <= self.current_time:
            events.append(heapq.heappop(self.active_moves))
        
        moves = [event for event in events if isinstance(event[2], Move)]
        landings = [event for event in events if isinstance(event[2], Landing)]
        
        for _, _, move in moves:
            if (move.start_row, move.start_col) in self.moving_pieces: self.moving_pieces.remove((move.start_row, move.start_col))
            
            if self._is_trap_triggered(move.end_row, move.end_col, move.piece):
                self.board.remove_piece(move.start_row, move.start_col)
                continue
            
            target = self.board.get_piece(move.end_row, move.end_col)
            if len(target) == 2 and target[1] == 'K': self.game_over = True
            
            piece = move.piece
            if piece[1] == 'P':
                if (piece[0] == 'w' and move.end_row == 0) or (piece[0] == 'b' and move.end_row == self.board.rows - 1): piece = piece[0] + 'Q'
            
            self.board.move_piece(move.start_row, move.start_col, move.end_row, move.end_col, piece)
            self.moved_pieces.add((move.end_row, move.end_col))
            
        for _, _, landing in landings:
            self.airborne.remove(landing.row, landing.col)
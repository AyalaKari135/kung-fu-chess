# Git repo: https://github.com/AyalaKari135/kung-fu-chess.git
import sys
from board import Board
from game_manager import GameManager
from piece import PawnStrategy, KnightStrategy, KingStrategy, RookStrategy, BishopStrategy, QueenStrategy

DEFAULT_STRATEGIES = {
    'P': PawnStrategy(), 'N': KnightStrategy(), 'K': KingStrategy(),
    'R': RookStrategy(), 'B': BishopStrategy(), 'Q': QueenStrategy()
}

def main():
    input_data = sys.stdin.read()
    if not input_data.strip(): return
    parts = input_data.split("Commands:")
    board_part = parts[0].replace("Board:", "").strip()
    matrix, error = Board.validate(board_part)
    if error:
        print(error)
        return
    game = GameManager(Board(matrix), DEFAULT_STRATEGIES)
    if len(parts) > 1:
        for line in parts[1].strip().split('\n'):
            if "jump" in line:
                _, x, y = line.split()
                game.jump(int(x), int(y))
            elif "click" in line:
                _, x, y = line.split()
                game.click(int(x), int(y))
            elif "wait" in line:
                game.advance_time(int(line.split()[1]))
            elif "print board" in line:
                for r in game.board.get_rows(): print(" ".join(r))

if __name__ == "__main__":
    main()
import sys
from board import Board
from game_manager import GameManager

def main():
    input_data = sys.stdin.read()
    if not input_data.strip(): return
    parts = input_data.split("Commands:")
    board_part = parts[0].replace("Board:", "").strip()
    matrix, error = Board.validate(board_part)
    if error:
        print(error)
        return
    game = GameManager(matrix)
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
                for r in game.board.matrix: print(" ".join(r))

if __name__ == "__main__":
    main()
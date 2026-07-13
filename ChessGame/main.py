import sys
from kungfu_chess.io.board_io import BoardParser, BoardPrinter
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller


# Reads a script from stdin and prints the output of each "print board" command.
# Input format:
#   Board:        — starts the board definition
#   <board rows>  — piece tokens separated by spaces
#   Commands:     — starts the command section
#   click <x> <y> — simulates a user click
#   jump <x> <y>  — makes a piece airborne
#   wait <ms>     — advances simulated time
#   print board   — prints the current logical board state
def run(script: str) -> None:
    lines = [line.rstrip() for line in script.split('\n')]

    # Find "Board:" header.
    board_start = None
    for i, line in enumerate(lines):
        if line.strip() == 'Board:':
            board_start = i + 1
            break
    if board_start is None:
        return

    # Collect board rows until "Commands:".
    board_lines = []
    commands_start = None
    for i in range(board_start, len(lines)):
        if lines[i].strip() == 'Commands:':
            commands_start = i + 1
            break
        board_lines.append(lines[i])

    try:
        board = BoardParser().parse('\n'.join(board_lines).strip())
    except ValueError as e:
        print(str(e))
        return

    engine = GameEngine(board, RuleEngine(), RealTimeArbiter())
    controller = Controller(BoardMapper(), engine)
    printer = BoardPrinter()

    if commands_start is None:
        return

    for line in lines[commands_start:]:
        line = line.strip()
        if not line:
            continue
        if line.startswith('click'):
            parts = line.split()
            controller.click(int(parts[1]), int(parts[2]))
        elif line.startswith('jump'):
            parts = line.split()
            pos = BoardMapper().pixel_to_cell(int(parts[1]), int(parts[2]), board)
            if pos is not None:
                engine.request_jump(pos)
        elif line.startswith('wait'):
            engine.wait(int(line.split()[1]))
        elif line == 'print board':
            print(printer.print(board))


if __name__ == '__main__':
    script = sys.stdin.read()
    run(script)

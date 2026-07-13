from kungfu_chess.io.board_io import BoardParser, BoardPrinter
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller


# Executes a text-based integration test script through the real command path.
class ScriptRunner:

    # Runs the script and returns one string per "print board" command.
    def run(self, script: str) -> list:
        lines = [line.rstrip() for line in script.strip().split('\n')]
        board_lines = []
        i = 0

        # Find the "Board" keyword.
        while i < len(lines) and lines[i].strip() != 'Board':
            i += 1
        i += 1

        # Collect board rows until a blank line or the first command.
        while i < len(lines):
            line = lines[i]
            if line == '' or line.startswith('click') or line.startswith('wait') or line == 'print board':
                break
            board_lines.append(line)
            i += 1

        command_lines = lines[i:]
        board = BoardParser().parse('\n'.join(board_lines))
        engine = GameEngine(board, RuleEngine(), RealTimeArbiter())
        controller = Controller(BoardMapper(), engine)
        printer = BoardPrinter()
        outputs = []

        for line in command_lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith('click'):
                _, x, y = line.split()
                controller.click(int(x), int(y))
            elif line.startswith('wait'):
                engine.wait(int(line.split()[1]))
            elif line == 'print board':
                outputs.append(printer.print(board))

        return outputs

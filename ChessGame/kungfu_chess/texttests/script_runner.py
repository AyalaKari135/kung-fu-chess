from __future__ import annotations
from kungfu_chess.io.board_parser import BoardParser
from kungfu_chess.io.board_printer import BoardPrinter
from kungfu_chess.rules.rule_engine import RuleEngine
from kungfu_chess.realtime.real_time_arbiter import RealTimeArbiter
from kungfu_chess.engine.game_engine import GameEngine
from kungfu_chess.input.board_mapper import BoardMapper
from kungfu_chess.input.controller import Controller


class ScriptRunner:
    """Runs a text script and returns the output of every 'print board' command."""

    def run(self, script: str) -> list[str]:
        lines = [line.rstrip() for line in script.split("\n")]

        # Find board section — supports both "Board:" and "Board" (no colon)
        board_start = None
        for i, line in enumerate(lines):
            if line.strip().rstrip(":") == "Board":
                board_start = i + 1
                break
        if board_start is None:
            return []

        # Collect board rows until blank line or a commands keyword
        board_lines = []
        commands_start = None
        for i in range(board_start, len(lines)):
            stripped = lines[i].strip()
            if stripped.rstrip(":") == "Commands":
                commands_start = i + 1
                break
            if stripped == "" and board_lines:
                commands_start = i + 1
                break
            board_lines.append(lines[i])

        try:
            board = BoardParser().parse("\n".join(board_lines).strip())
        except ValueError as e:
            return [str(e)]

        engine = GameEngine(board, RuleEngine(), RealTimeArbiter())
        controller = Controller(BoardMapper(), engine)
        printer = BoardPrinter()
        results: list[str] = []

        if commands_start is None:
            return results

        for line in lines[commands_start:]:
            line = line.strip()
            if not line:
                continue
            if line.startswith("click"):
                parts = line.split()
                controller.click(int(parts[1]), int(parts[2]))
            elif line.startswith("jump"):
                parts = line.split()
                pos = BoardMapper().pixel_to_cell(int(parts[1]), int(parts[2]), board)
                if pos is not None:
                    engine.request_jump(pos)
            elif line.startswith("wait"):
                engine.wait(int(line.split()[1]))
            elif line == "print board":
                results.append(printer.print(board))

        return results

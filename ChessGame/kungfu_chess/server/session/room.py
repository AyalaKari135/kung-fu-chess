import json
from kungfu_chess.io.board_io import BoardParser, STANDARD_STARTING_POSITION
from kungfu_chess.model.board import Board
from kungfu_chess.model.piece import PieceKind
from kungfu_chess.model.position import Position


class Room:
    def __init__(self):
        self.players: dict = {}
        self.usernames: dict = {}
        self.ratings: dict = {}
        self.viewers: list = []
        self.board: Board = BoardParser().parse(STANDARD_STARTING_POSITION)
        self.game_over = False
        self._resign_task = None
        self.move_seq = 0

    def add_player(self, ws, username: str, rating: int) -> str | None:
        for color in ("w", "b"):
            if color not in self.players:
                self.players[color] = ws
                self.usernames[color] = username
                self.ratings[color] = rating
                return color
        return None

    def add_viewer(self, ws) -> None:
        self.viewers.append(ws)

    def is_ready(self) -> bool:
        return "w" in self.players and "b" in self.players

    def remove_player(self, ws) -> str | None:
        for c, p in list(self.players.items()):
            if p is ws:
                del self.players[c]
                return c
        return None

    def apply_step(self, piece, dst: Position) -> None:
        captured = self.board.get_piece(dst)
        if captured:
            self.board.remove_piece(dst)
        self.board.move_piece(piece.position, dst)
        self.move_seq += 1

    async def broadcast(self, msg: dict) -> None:
        data = json.dumps(msg)
        for ws in list(self.players.values()) + self.viewers:
            try:
                await ws.send(data)
            except Exception:
                pass

    def king_captured(self) -> str | None:
        kings = {p.color.value for p in self.board._cells.values()
                 if p.kind == PieceKind.KING}
        if "w" not in kings:
            return "b"
        if "b" not in kings:
            return "w"
        return None

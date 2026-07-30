from __future__ import annotations
import sqlite3
import pathlib
from typing import Optional
from kungfu_chess.server.persistence.repositories import (
    User, Game, MoveRecord,
    UserRepository, GameRepository, MoveHistoryRepository,
    DEFAULT_RATING,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username      TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    rating        INTEGER NOT NULL DEFAULT 1200
);
CREATE TABLE IF NOT EXISTS games (
    game_id        TEXT PRIMARY KEY,
    white_username TEXT NOT NULL,
    black_username TEXT NOT NULL,
    winner         TEXT
);
CREATE TABLE IF NOT EXISTS move_history (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id  TEXT NOT NULL,
    move_seq INTEGER NOT NULL,
    color    TEXT NOT NULL,
    from_sq  TEXT NOT NULL,
    to_sq    TEXT NOT NULL,
    piece_id TEXT NOT NULL,
    FOREIGN KEY (game_id) REFERENCES games(game_id)
);
"""


def _connect(db_path: str | pathlib.Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.executescript(_SCHEMA)
    conn.commit()
    return conn


class SqliteUserRepository(UserRepository):
    def __init__(self, db_path: str | pathlib.Path) -> None:
        self._path = db_path

    def get(self, username: str) -> Optional[User]:
        conn = _connect(self._path)
        try:
            row = conn.execute(
                "SELECT username, password_hash, rating FROM users WHERE username=?",
                (username,)
            ).fetchone()
            return User(*row) if row else None
        finally:
            conn.close()

    def create(self, user: User) -> None:
        conn = _connect(self._path)
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, rating) VALUES (?,?,?)",
                (user.username, user.password_hash, user.rating)
            )
            conn.commit()
        finally:
            conn.close()

    def update_rating(self, username: str, new_rating: int) -> None:
        conn = _connect(self._path)
        try:
            conn.execute("UPDATE users SET rating=? WHERE username=?", (new_rating, username))
            conn.commit()
        finally:
            conn.close()


class SqliteGameRepository(GameRepository):
    def __init__(self, db_path: str | pathlib.Path) -> None:
        self._path = db_path

    def create(self, game: Game) -> None:
        conn = _connect(self._path)
        try:
            conn.execute(
                "INSERT INTO games (game_id, white_username, black_username, winner) VALUES (?,?,?,?)",
                (game.game_id, game.white_username, game.black_username, game.winner)
            )
            conn.commit()
        finally:
            conn.close()

    def finish(self, game_id: str, winner: str) -> None:
        conn = _connect(self._path)
        try:
            conn.execute("UPDATE games SET winner=? WHERE game_id=?", (winner, game_id))
            conn.commit()
        finally:
            conn.close()


class SqliteMoveHistoryRepository(MoveHistoryRepository):
    def __init__(self, db_path: str | pathlib.Path) -> None:
        self._path = db_path

    def append(self, record: MoveRecord) -> None:
        conn = _connect(self._path)
        try:
            conn.execute(
                "INSERT INTO move_history (game_id, move_seq, color, from_sq, to_sq, piece_id) "
                "VALUES (?,?,?,?,?,?)",
                (record.game_id, record.move_seq, record.color,
                 record.from_sq, record.to_sq, record.piece_id)
            )
            conn.commit()
        finally:
            conn.close()

    def get_game_moves(self, game_id: str) -> list[MoveRecord]:
        conn = _connect(self._path)
        try:
            rows = conn.execute(
                "SELECT game_id, move_seq, color, from_sq, to_sq, piece_id "
                "FROM move_history WHERE game_id=? ORDER BY move_seq",
                (game_id,)
            ).fetchall()
            return [MoveRecord(*r) for r in rows]
        finally:
            conn.close()

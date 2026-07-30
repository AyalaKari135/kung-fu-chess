from __future__ import annotations
"""
PostgreSQL repository implementations.
Uses psycopg2 (sync) — same calling convention as the SQLite repositories.
NOTE: blocking DB calls run in the async event loop; wrap with asyncio.to_thread
for high-concurrency production use (tracked as a follow-up, same as SQLite).
Schema bootstrap uses a session-level advisory lock to prevent the race where
multiple processes start simultaneously against a fresh database.
"""
import psycopg2
import psycopg2.extras
from typing import Optional
from kungfu_chess.server.persistence.repositories import (
    User, Game, MoveRecord,
    UserRepository, GameRepository, MoveHistoryRepository,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username      TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    rating        INTEGER NOT NULL DEFAULT 1200
);
CREATE TABLE IF NOT EXISTS games (
    game_id        TEXT PRIMARY KEY,
    white_username TEXT NOT NULL REFERENCES users(username),
    black_username TEXT NOT NULL REFERENCES users(username),
    winner         TEXT
);
CREATE TABLE IF NOT EXISTS move_history (
    id       SERIAL PRIMARY KEY,
    game_id  TEXT NOT NULL REFERENCES games(game_id),
    move_seq INTEGER NOT NULL,
    color    TEXT NOT NULL,
    from_sq  TEXT NOT NULL,
    to_sq    TEXT NOT NULL,
    piece_id TEXT NOT NULL
);
"""

_ADVISORY_LOCK_KEY = 987654321  # arbitrary stable integer for schema bootstrap


def connect(dsn: str) -> psycopg2.extensions.connection:
    """Open a connection and bootstrap the schema (safe for concurrent processes)."""
    conn = psycopg2.connect(dsn)
    conn.autocommit = False
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_lock(%s)", (_ADVISORY_LOCK_KEY,))
        try:
            cur.execute(_SCHEMA)
            conn.commit()
        finally:
            cur.execute("SELECT pg_advisory_unlock(%s)", (_ADVISORY_LOCK_KEY,))
    return conn


class PostgresUserRepository(UserRepository):
    def __init__(self, conn: psycopg2.extensions.connection) -> None:
        self._conn = conn

    def get(self, username: str) -> Optional[User]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT username, password_hash, rating FROM users WHERE username=%s",
                (username,)
            )
            row = cur.fetchone()
            return User(*row) if row else None

    def create(self, user: User) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, password_hash, rating) VALUES (%s,%s,%s)",
                (user.username, user.password_hash, user.rating)
            )
        self._conn.commit()

    def update_rating(self, username: str, new_rating: int) -> None:
        with self._conn.cursor() as cur:
            cur.execute("UPDATE users SET rating=%s WHERE username=%s", (new_rating, username))
        self._conn.commit()


class PostgresGameRepository(GameRepository):
    def __init__(self, conn: psycopg2.extensions.connection) -> None:
        self._conn = conn

    def create(self, game: Game) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO games (game_id, white_username, black_username, winner) "
                "VALUES (%s,%s,%s,%s)",
                (game.game_id, game.white_username, game.black_username, game.winner)
            )
        self._conn.commit()

    def finish(self, game_id: str, winner: str) -> None:
        with self._conn.cursor() as cur:
            cur.execute("UPDATE games SET winner=%s WHERE game_id=%s", (winner, game_id))
        self._conn.commit()


class PostgresMoveHistoryRepository(MoveHistoryRepository):
    def __init__(self, conn: psycopg2.extensions.connection) -> None:
        self._conn = conn

    def append(self, record: MoveRecord) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO move_history (game_id, move_seq, color, from_sq, to_sq, piece_id) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (record.game_id, record.move_seq, record.color,
                 record.from_sq, record.to_sq, record.piece_id)
            )
        self._conn.commit()

    def get_game_moves(self, game_id: str) -> list[MoveRecord]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT game_id, move_seq, color, from_sq, to_sq, piece_id "
                "FROM move_history WHERE game_id=%s ORDER BY move_seq",
                (game_id,)
            )
            return [MoveRecord(*r) for r in cur.fetchall()]

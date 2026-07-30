from __future__ import annotations
from typing import Optional
from kungfu_chess.server.persistence.repositories import (
    User, Game, MoveRecord,
    UserRepository, GameRepository, MoveHistoryRepository,
)


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._users: dict[str, User] = {}

    def get(self, username: str) -> Optional[User]:
        return self._users.get(username)

    def create(self, user: User) -> None:
        if user.username in self._users:
            raise ValueError(f"User '{user.username}' already exists")
        self._users[user.username] = user

    def update_rating(self, username: str, new_rating: int) -> None:
        if username in self._users:
            self._users[username].rating = new_rating


class InMemoryGameRepository(GameRepository):
    def __init__(self) -> None:
        self._games: dict[str, Game] = {}

    def create(self, game: Game) -> None:
        self._games[game.game_id] = game

    def finish(self, game_id: str, winner: str) -> None:
        if game_id in self._games:
            self._games[game_id].winner = winner


class InMemoryMoveHistoryRepository(MoveHistoryRepository):
    def __init__(self) -> None:
        self._moves: list[MoveRecord] = []

    def append(self, record: MoveRecord) -> None:
        self._moves.append(record)

    def get_game_moves(self, game_id: str) -> list[MoveRecord]:
        return [m for m in self._moves if m.game_id == game_id]

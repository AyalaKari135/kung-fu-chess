from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

DEFAULT_RATING = 1200


@dataclass
class User:
    username: str
    password_hash: str
    rating: int = DEFAULT_RATING


@dataclass
class Game:
    game_id: str
    white_username: str
    black_username: str
    winner: Optional[str] = None   # "w" | "b" | None (in progress)


@dataclass
class MoveRecord:
    game_id: str
    move_seq: int
    color: str
    from_sq: str
    to_sq: str
    piece_id: str


class UserRepository(ABC):
    @abstractmethod
    def get(self, username: str) -> Optional[User]: ...

    @abstractmethod
    def create(self, user: User) -> None: ...

    @abstractmethod
    def update_rating(self, username: str, new_rating: int) -> None: ...


class GameRepository(ABC):
    @abstractmethod
    def create(self, game: Game) -> None: ...

    @abstractmethod
    def finish(self, game_id: str, winner: str) -> None: ...


class MoveHistoryRepository(ABC):
    @abstractmethod
    def append(self, record: MoveRecord) -> None: ...

    @abstractmethod
    def get_game_moves(self, game_id: str) -> list[MoveRecord]: ...

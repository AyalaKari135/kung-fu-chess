from __future__ import annotations
import asyncio
import time

ELO_WINDOW = 100
MATCH_TIMEOUT = 60


class Matchmaker:
    def __init__(self):
        self._waiting: list = []

    def find_opponent(self, rating: int) -> dict | None:
        opponent = next(
            (e for e in self._waiting if abs(e["rating"] - rating) <= ELO_WINDOW), None
        )
        if opponent:
            self._waiting.remove(opponent)
        return opponent

    def add_to_queue(self, entry: dict) -> None:
        self._waiting.append(entry)

    def remove_from_queue(self, ws) -> None:
        self._waiting[:] = [e for e in self._waiting if e["ws"] is not ws]

    def remove_from_queue_by_username(self, username: str) -> None:
        self._waiting[:] = [e for e in self._waiting if e["username"] != username]

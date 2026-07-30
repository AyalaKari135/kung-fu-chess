from __future__ import annotations
import pathlib
import bcrypt
from kungfu_chess.server.persistence.repositories import (
    User, UserRepository, DEFAULT_RATING
)

ELO_K = 32

_DEFAULT_DB = pathlib.Path(__file__).parent / "players.db"


# ── ELO helper ────────────────────────────────────────────────────────────────

def _elo(rw: int, rl: int) -> tuple[int, int]:
    ew = 1 / (1 + 10 ** ((rl - rw) / 400))
    new_rw = round(rw + ELO_K * (1 - ew))
    new_rl = max(0, round(rl + ELO_K * (0 - (1 - ew))))
    return new_rw, new_rl


# ── Core service (repository-agnostic) ───────────────────────────────────────

class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._users = user_repo

    def login_or_register(self, username: str, password: str) -> dict:
        user = self._users.get(username)
        if user is None:
            hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
            self._users.create(User(username, hashed, DEFAULT_RATING))
            return {"ok": True, "rating": DEFAULT_RATING, "registered": False}
        if bcrypt.checkpw(password.encode(), user.password_hash.encode()):
            return {"ok": True, "rating": user.rating, "registered": True}
        return {"ok": False, "reason": "wrong_password"}

    def update_ratings(self, winner: str, loser: str) -> tuple[int, int]:
        wu = self._users.get(winner)
        lu = self._users.get(loser)
        if not wu or not lu:
            return DEFAULT_RATING, DEFAULT_RATING
        new_rw, new_rl = _elo(wu.rating, lu.rating)
        self._users.update_rating(winner, new_rw)
        self._users.update_rating(loser, new_rl)
        return new_rw, new_rl


# ── Factory functions ─────────────────────────────────────────────────────────

def create_sqlite_backed_service(
    db_path: str | pathlib.Path = _DEFAULT_DB,
) -> AuthService:
    from kungfu_chess.server.persistence.sqlite_repositories import SqliteUserRepository
    return AuthService(SqliteUserRepository(db_path))


def create_postgres_backed_service(dsn: str) -> tuple[AuthService, object]:
    """Returns (AuthService, raw_connection) so the caller can share the
    connection to build GameRepository / MoveHistoryRepository too."""
    from kungfu_chess.server.persistence.postgres_repositories import (
        connect, PostgresUserRepository
    )
    conn = connect(dsn)
    return AuthService(PostgresUserRepository(conn)), conn


# ── Module-level convenience functions (used by existing main.py / game_handler.py) ──

_default_service: AuthService | None = None


def _get_default() -> AuthService:
    global _default_service
    if _default_service is None:
        _default_service = create_sqlite_backed_service()
    return _default_service


def login_or_register(username: str, password: str) -> dict:
    return _get_default().login_or_register(username, password)


def update_ratings(winner: str, loser: str) -> tuple[int, int]:
    return _get_default().update_ratings(winner, loser)

"""
Repository contract tests.
Each *Contract class defines the shared behaviour every implementation must satisfy.
Test*InMemory and Test*Sqlite run the contract against the two local backends.
Test*Postgres runs against a real PostgreSQL instance — skipped automatically
when psycopg2 is unavailable or POSTGRES_DSN env-var is not set.
"""
from __future__ import annotations
import os
import pathlib
import tempfile
import pytest

from kungfu_chess.server.persistence.repositories import (
    User, Game, MoveRecord, DEFAULT_RATING,
)
from kungfu_chess.server.persistence.in_memory_repositories import (
    InMemoryUserRepository, InMemoryGameRepository, InMemoryMoveHistoryRepository,
)
from kungfu_chess.server.persistence.sqlite_repositories import (
    SqliteUserRepository, SqliteGameRepository, SqliteMoveHistoryRepository,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _tmp_db():
    f = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    f.close()
    return f.name


# ── UserRepository contract ───────────────────────────────────────────────────

class UserRepositoryContract:
    def make_repo(self) -> object:
        raise NotImplementedError

    def test_get_missing_returns_none(self):
        assert self.make_repo().get("nobody") is None

    def test_create_and_get(self):
        repo = self.make_repo()
        repo.create(User("alice", "hash_a", 1200))
        u = repo.get("alice")
        assert u.username == "alice"
        assert u.rating == 1200

    def test_update_rating(self):
        repo = self.make_repo()
        repo.create(User("bob", "hash_b", 1200))
        repo.update_rating("bob", 1250)
        assert repo.get("bob").rating == 1250

    def test_duplicate_create_raises(self):
        repo = self.make_repo()
        repo.create(User("carol", "h", 1200))
        with pytest.raises(Exception):
            repo.create(User("carol", "h2", 1200))


class TestInMemoryUserRepository(UserRepositoryContract):
    def make_repo(self): return InMemoryUserRepository()


class TestSqliteUserRepository(UserRepositoryContract):
    def make_repo(self): return SqliteUserRepository(_tmp_db())


# ── GameRepository contract ───────────────────────────────────────────────────

class GameRepositoryContract:
    def make_repo(self) -> object:
        raise NotImplementedError

    def test_create_and_finish(self):
        repo = self.make_repo()
        repo.create(Game("g1", "alice", "bob"))
        repo.finish("g1", "w")

    def test_finish_nonexistent_is_noop(self):
        repo = self.make_repo()
        repo.finish("nope", "w")   # must not raise


class TestInMemoryGameRepository(GameRepositoryContract):
    def make_repo(self): return InMemoryGameRepository()


class TestSqliteGameRepository(GameRepositoryContract):
    def make_repo(self):
        db = _tmp_db()
        # games table has no FK to users in SQLite (no PRAGMA foreign_keys)
        return SqliteGameRepository(db)


# ── MoveHistoryRepository contract ───────────────────────────────────────────

class MoveHistoryRepositoryContract:
    def make_repos(self):
        raise NotImplementedError   # returns (game_repo, move_repo)

    def test_append_and_retrieve(self):
        game_repo, move_repo = self.make_repos()
        game_repo.create(Game("g1", "alice", "bob"))
        move_repo.append(MoveRecord("g1", 1, "w", "e2", "e4", "piece_0"))
        move_repo.append(MoveRecord("g1", 2, "b", "e7", "e5", "piece_16"))
        moves = move_repo.get_game_moves("g1")
        assert len(moves) == 2
        assert moves[0].from_sq == "e2"
        assert moves[1].color == "b"

    def test_get_moves_empty(self):
        _, move_repo = self.make_repos()
        assert move_repo.get_game_moves("no_such_game") == []


class TestInMemoryMoveHistoryRepository(MoveHistoryRepositoryContract):
    def make_repos(self):
        return InMemoryGameRepository(), InMemoryMoveHistoryRepository()


class TestSqliteMoveHistoryRepository(MoveHistoryRepositoryContract):
    def make_repos(self):
        db = _tmp_db()
        return SqliteGameRepository(db), SqliteMoveHistoryRepository(db)


# ── AuthService integration ───────────────────────────────────────────────────

class TestAuthServiceWithInMemory:
    def _svc(self):
        from kungfu_chess.server.auth.auth_service import AuthService
        return AuthService(InMemoryUserRepository())

    def test_register_new_user(self):
        svc = self._svc()
        r = svc.login_or_register("alice", "pass")
        assert r["ok"] is True
        assert r["rating"] == DEFAULT_RATING
        assert r["registered"] is False

    def test_login_existing_user(self):
        svc = self._svc()
        svc.login_or_register("alice", "pass")
        r = svc.login_or_register("alice", "pass")
        assert r["ok"] is True
        assert r["registered"] is True

    def test_wrong_password(self):
        svc = self._svc()
        svc.login_or_register("alice", "pass")
        r = svc.login_or_register("alice", "wrong")
        assert r["ok"] is False

    def test_update_ratings(self):
        svc = self._svc()
        svc.login_or_register("alice", "p")
        svc.login_or_register("bob", "p")
        rw, rl = svc.update_ratings("alice", "bob")
        assert rw > DEFAULT_RATING
        assert rl < DEFAULT_RATING


# ── PostgreSQL tests (skipped when POSTGRES_DSN not set) ─────────────────────

POSTGRES_DSN = os.environ.get("POSTGRES_DSN", "")

postgres_skip = pytest.mark.skipif(
    not POSTGRES_DSN,
    reason="POSTGRES_DSN env var not set"
)


@postgres_skip
class TestPostgresUserRepository(UserRepositoryContract):
    def make_repo(self):
        from kungfu_chess.server.persistence.postgres_repositories import (
            connect, PostgresUserRepository
        )
        return PostgresUserRepository(connect(POSTGRES_DSN))


@postgres_skip
class TestPostgresGameRepository(GameRepositoryContract):
    def make_repo(self):
        from kungfu_chess.server.persistence.postgres_repositories import (
            connect, PostgresUserRepository, PostgresGameRepository
        )
        conn = connect(POSTGRES_DSN)
        # create users so FK constraint is satisfied
        user_repo = PostgresUserRepository(conn)
        for name in ("alice", "bob"):
            try:
                user_repo.create(User(name, "h", 1200))
            except Exception:
                conn.rollback()
        return PostgresGameRepository(conn)


@postgres_skip
class TestPostgresMoveHistoryRepository(MoveHistoryRepositoryContract):
    def make_repos(self):
        from kungfu_chess.server.persistence.postgres_repositories import (
            connect, PostgresUserRepository, PostgresGameRepository,
            PostgresMoveHistoryRepository
        )
        conn = connect(POSTGRES_DSN)
        user_repo = PostgresUserRepository(conn)
        for name in ("alice", "bob"):
            try:
                user_repo.create(User(name, "h", 1200))
            except Exception:
                conn.rollback()
        return PostgresGameRepository(conn), PostgresMoveHistoryRepository(conn)


@postgres_skip
class TestConcurrentSchemaBootstrap:
    """Reproduces the race where multiple processes bootstrap simultaneously."""
    def test_concurrent_connect(self):
        import threading
        from kungfu_chess.server.persistence.postgres_repositories import connect
        errors = []

        def _connect():
            try:
                connect(POSTGRES_DSN)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=_connect) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == [], f"Concurrent bootstrap failed: {errors}"

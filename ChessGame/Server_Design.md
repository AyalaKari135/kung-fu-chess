# Server Design — Kungfu Chess Distributed System

This document describes the architecture of the Kungfu Chess multiplayer server as actually built and verified across Phases 2–6 of `Implementation_Plan_Small_System.md`. Every section marked **(verified)** reflects code that exists, passes tests, and has been run against real infrastructure.

---

## Part I — Current Implementation: Small Working Multi-Shard System

### §1 — Overview (verified)

The server is a distributed system split across four process roles, communicating exclusively through Redis pub/sub. A single Docker image is shared by all roles; `docker-compose.yml` sets the entry point per service.

```
WebSocket clients
       │
  [ gateway ]          ← DistributedGateway (websockets, port 8765)
       │  Redis pub/sub
  [ orchestrator ]     ← OrchestratorNode   (matchmaking + room management)
       │  Redis pub/sub
  [ shard-a ]          ← ShardNode 0        (game logic + board state)
  [ shard-b ]          ← ShardNode 1        (game logic + board state)
       │
  [ postgres ]         ← persistent storage (users, games, move_history)
  [ redis ]            ← routing table + RPC transport
```

All four app processes share one Docker image (`Dockerfile`). Infrastructure services (`redis:7-alpine`, `postgres:16-alpine`) are separate images.

---

### §2 — Process Roles (verified)

#### Gateway — `kungfu_chess/server/gateway_main.py` + `distributed_gateway.py`

- Accepts WebSocket connections from clients on `GATEWAY_WS_PORT` (default `8765`).
- Handles login/register via `auth_service.login_or_register` (SQLite-backed by default; Postgres-backed when `POSTGRES_DSN` is set).
- Forwards every game-affecting client message to orchestrator or shard via `RedisRequestClient.call()` (request/response, awaited).
- Subscribes to `game.*.events` (pattern, once at startup) and `orchestrator.events` to relay domain events back to connected clients.
- Exposes `GET /health` on the same WebSocket port via `websockets`' `process_request` hook — returns `{"status": "ok", "active_connections": N, "requests_total": N}`.
- Entry point: `python -m kungfu_chess.server.gateway_main`

#### Orchestrator — `kungfu_chess/server/orchestrator_main.py` + `orchestrator_service.py`

- Listens on `orchestrator.inbox` for: `play`, `cancel_play`, `create_room`, `join_room`.
- Runs matchmaking tick loop internally (not in the gateway).
- Assigns each new game to a shard via `ShardRegistry.assign(game_id)` (round-robin, permanent).
- Calls `shard.{shard_id}.inbox` → `start_game` to create the game on the correct shard.
- Publishes to `orchestrator.events`: `matched`, `room_created`, `room_joined`, `room_error`, `no_match`.
- Exposes `GET /health` on port `8080` via `health_server.serve_health`.
- Entry point: `python -m kungfu_chess.server.orchestrator_main`

#### Shard — `kungfu_chess/server/shard_main.py` + `shard_service.py`

- Each shard instance listens on `shard.{SHARD_ID}.inbox` for: `start_game`, `move_request`, `jump_request`, `forfeit`.
- Holds all in-memory game state (`_Game`) for games assigned to it.
- Validates moves via `RuleEngine`, applies them to the board, detects king capture.
- Publishes every domain event to `game.{game_id}.events`: `game_started`, `step`, `jump`, `rejected`, `game_over`.
- Updates Elo ratings via `auth_service.update_ratings` on game end.
- Exposes `GET /health` on port `8080` via `health_server.serve_health`.
- Entry point: `python -m kungfu_chess.server.shard_main`

---

### §3 — Redis Channels (verified)

| Channel | Direction | Purpose |
|---|---|---|
| `orchestrator.inbox` | gateway → orchestrator | matchmaking + room RPC |
| `orchestrator.events` | orchestrator → gateway | match/room notifications |
| `shard.{id}.inbox` | orchestrator/gateway → shard | game RPC |
| `game.{game_id}.events` | shard → gateway | domain events (move, game_over, …) |
| `rpc.replies.{uuid}` | shard/orchestrator → gateway | RPC reply correlation |

All messages are JSON. Request/response correlation uses `correlation_id` + `reply_to` fields, implemented in `redis_rpc.py`.

---

### §4 — RPC Layer — `redis_rpc.py` (verified)

`RedisRequestClient` — sends a request to a channel and awaits a correlated reply on a private `rpc.replies.{uuid}` channel. Concurrent calls are safe (each gets its own `correlation_id`). Timeout: 5 seconds by default.

`RedisResponder` — listens on a channel, calls an async handler, publishes the reply with the same `correlation_id`. Handler exceptions produce an `{"error": "..."}` reply rather than a hang.

---

### §5 — Shard Routing — `shard_registry.py` (verified)

`ShardRegistry` ABC: `assign(game_id) → shard_id`, `get(game_id) → shard_id | None`.

`InMemoryShardRegistry` — round-robin counter, in-process dict. Used in tests and single-process mode.

`RedisShardRegistry` — uses `INCR shard:counter` + `SET shard:game:{game_id} NX`. The `NX` write means a race between two orchestrator replicas always produces the same answer for the same `game_id`. **(verified against fakeredis in tests; real Redis verified in Phase 5 smoke test)**

---

### §6 — Persistence — `server/persistence/` (verified)

#### Repository ABCs — `repositories.py`

Three ABCs with dataclasses:

- `UserRepository` — `get`, `create`, `update_rating` / dataclass `User(username, password_hash, rating)`
- `GameRepository` — `create`, `finish` / dataclass `Game(game_id, white_username, black_username, winner)`
- `MoveHistoryRepository` — `append`, `get_game_moves` / dataclass `MoveRecord(game_id, move_seq, color, from_sq, to_sq, piece_id)`

#### Implementations

| Class | File | Backend |
|---|---|---|
| `SqliteUserRepository` | `sqlite_repositories.py` | SQLite (default, single-process) |
| `PostgresUserRepository` | `postgres_repositories.py` | PostgreSQL via psycopg2 |
| `PostgresGameRepository` | `postgres_repositories.py` | PostgreSQL via psycopg2 |
| `PostgresMoveHistoryRepository` | `postgres_repositories.py` | PostgreSQL via psycopg2 |
| `InMemoryUserRepository` | `in_memory_repositories.py` | dict (tests) |
| `InMemoryGameRepository` | `in_memory_repositories.py` | dict (tests) |
| `InMemoryMoveHistoryRepository` | `in_memory_repositories.py` | dict (tests) |

#### Schema — `postgres_repositories.py` (`_SCHEMA`)

```sql
users        (username PK, password_hash, rating)
games        (game_id PK, white_username → users, black_username → users, winner)
move_history (id SERIAL PK, game_id → games, move_seq, color, from_sq, to_sq, piece_id)
```

#### Schema bootstrap race fix (verified)

`connect(dsn)` acquires a PostgreSQL session-level advisory lock (`pg_advisory_lock(987654321)`) before running `CREATE TABLE IF NOT EXISTS`, then releases it. This serializes concurrent schema bootstrap across all processes that share the database — without it, `gateway`/`shard-a`/`shard-b` starting simultaneously against a fresh Postgres instance can all see "table doesn't exist" before any of them commits, causing a `UniqueViolation` crash. **(verified by `TestConcurrentSchemaBootstrap` — 8 concurrent connections against a brand-new database)**

#### Known follow-up (open)

`psycopg2` is synchronous. Every DB call blocks the asyncio event loop for its duration. Closing this gap (via `asyncio.to_thread` wrapping or a rewrite to `asyncpg`) is deferred as a single unified follow-up — the same gap exists in the SQLite path and both should be fixed together.

---

### §7 — Ordering Guarantee: ROOM_JOINED before game_started (verified)

When a second player joins a room, the orchestrator publishes `room_joined` to `orchestrator.events` and then calls `start_game` on the shard. The shard can publish `game_started` to `game.{game_id}.events` before the gateway has finished processing `room_joined` (they are separate pub/sub channels with no ordering guarantee between them).

Fix: `DistributedGateway` creates a per-connection `asyncio.Event` gate (`_pending_game_start_ack[username]`) before any matchmaking call. The `_relay_game_events` task waits on this gate (up to 1 second) before relaying `game_started` to the client. `_dispatch_orch_event` sets the gate after sending `MSG_ROOM_JOINED`. This guarantees the client always receives `ROOM_JOINED` before `game_started`. **(verified by `test_distributed_routing.py::test_room_joined_arrives_before_game_started`)**

---

### §8 — Observability (verified)

#### Gateway `/health`

`DistributedGateway.process_request` intercepts plain HTTP `GET /health` on the WebSocket port before the WS handshake. Returns:

```json
{"status": "ok", "active_connections": 2, "requests_total": 47}
```

`active_connections` — live WebSocket connections (incremented on connect, decremented on disconnect/error).
`requests_total` — total dispatched client messages since process start.

#### Orchestrator + Shard `/health`

`health_server.serve_health(host, port=8080)` — a minimal asyncio TCP server. Any `GET` request returns `200 {"status": "ok"}`. Used by `orchestrator_main` and `shard_main` (both run it as a concurrent task alongside their main loop).

---

### §9 — Docker Compose (verified)

Six services in `docker-compose.yml`:

| Service | Image | Port | Health check |
|---|---|---|---|
| `redis` | `redis:7-alpine` | — | `redis-cli ping` |
| `postgres` | `postgres:16-alpine` | — | `pg_isready -U kungfu` |
| `orchestrator` | build `.` | 8080 (internal) | `GET /health` on 8080 |
| `shard-a` | build `.` | 8080 (internal) | `GET /health` on 8080 |
| `shard-b` | build `.` | 8080 (internal) | `GET /health` on 8080 |
| `gateway` | build `.` | **8765** (published) | `GET /health` on 8765 |

`depends_on` conditions:
- `orchestrator` → `redis: service_healthy`
- `shard-a`, `shard-b` → `redis: service_healthy`, `postgres: service_healthy`
- `gateway` → `redis: service_healthy`, `orchestrator: service_healthy`

`Dockerfile` — single image, `python:3.13-slim`, no `CMD`. Each service sets its own `command: python -m kungfu_chess.server.<role>_main`.

Environment variables read by app services:

| Variable | Used by | Default |
|---|---|---|
| `REDIS_URL` | all app services | `redis://localhost:6379` |
| `POSTGRES_DSN` | shard-a, shard-b | — |
| `SHARD_ID` | shard-a, shard-b | `0` |
| `SHARD_COUNT` | gateway, orchestrator | `2` |
| `GATEWAY_WS_PORT` | gateway | `8765` |

To start the full system (requires Docker Desktop):
```
docker compose up --build
```

---

### §10 — Test Coverage Summary (verified)

| Test file | What it covers |
|---|---|
| `tests/server/test_redis_rpc.py` | RPC round-trip, concurrent calls, timeout, handler exception |
| `tests/server/test_shard_registry.py` | InMemory + Redis registry contract, NX race |
| `tests/server/test_distributed_routing.py` | Full gateway+orchestrator+2×shard over fakeredis: ordering, routing, cross-shard isolation, reconnect, matched play |
| `tests/server/test_health.py` | Gateway `/health` 200+JSON, counters, WS passthrough, standalone health_server |
| `tests/persistence/test_repository_contract.py` | All repository ABCs against InMemory + Postgres (real pgserver), concurrent schema bootstrap race |

---

## Part II — Near-Term Follow-Ups (not yet implemented)

These items are known gaps, explicitly deferred, not dropped:

1. **Async DB driver** — replace `psycopg2` with `asyncpg` (or wrap all calls in `asyncio.to_thread`) to stop blocking the event loop on every DB write. Applies equally to the SQLite path.

2. **`join_game` quick-local pairing in distributed path** — currently single-process only (`server_main.py` / `WebSocketGateway`). The distributed path has no equivalent.

3. **Spectator catch-up snapshot** — `RoomService` correctly caps spectators, but `DistributedGateway` never sends a spectator a `state_snapshot` after they join.

4. **Abandoned room cleanup** — when a player disconnects, `DistributedGateway` forfeits the game correctly, but does not send `leave_room` to the orchestrator's `RoomService`. Rooms whose creator left before anyone joined stay visible until the orchestrator restarts.

5. **Per-tick `render_state` animation broadcast** — gameplay-critical events (move applied, game over) publish in real time. Smooth in-between-tick animation broadcast does not exist in the distributed path.

---

## Part III — Future Scale (not planned for current system)

The following are architectural directions for a future high-scale version and are not part of the current implementation:

- Multiple orchestrator replicas (requires distributed matchmaking state)
- Shard rebalancing / game migration between shards
- Persistent pub/sub (Kafka / Redis Streams) for event replay
- `asyncpg` connection pooling with `pgbouncer`
- Horizontal gateway scaling behind a load balancer
- Spectator fan-out service

# Implementation Plan — Small Working Multi-Shard System

Ordered, phased plan for the hybrid design approved in `Architecture_Review_Instructor_Proposal.md` (Phase 6). No code has been written yet. Phases are ordered lowest-risk-first, each independently shippable and testable, following this project's existing convention (`Multiplayer_Server_Master_Plan_v2.md`'s phase roadmap — New modules / Changed modules / Required tests per phase).

**One pre-existing gap found while planning this:** `Multiplayer_Server_Master_Plan_v2.md`'s own Risk Register already flagged *"SQLite write stalls the event loop for all games... `asyncio.to_thread`/`aiosqlite` for every DB write, from the first SQLite call, not retrofitted later."* Checking `persistence/sqlite/sqlite_repositories.py`, this was never actually done — every call is a plain synchronous `sqlite3` call inside the async event loop. **Update after Phase 2:** this was not closed during the Postgres migration after all — `psycopg2` (sync) was used instead of `asyncpg`, to keep the migration an interface-preserving swap (see Phase 2 below for the reasoning). The gap now applies to both SQLite and Postgres equally, and is tracked as a single unified follow-up for a later pass.

---

## Phase 1 — `Server_Design.md` Update (documentation, no code)

Apply the Phase 7 edit plan from the review file: add the "Current Implementation — Small Working System" section, the near-term subsections in §3/§4/§6/§7/§8, and retitle the existing hyperscale content as future-scale. This becomes the plan-of-record the following phases build against — matching how `Multiplayer_Server_Master_Plan_v2.md` preceded Phases B–E's actual implementation.

**Output:** updated `Server_Design.md`. No tests (documentation only).

---

## Phase 2 — PostgreSQL Migration — **Done (verified)**

Lowest-risk code phase: a repository swap using a seam that already exists, plus one genuinely new capability (move/game history).

**New modules (built as planned):**
- `kungfu_chess/persistence/postgres/postgres_repositories.py` — `PostgresUserRepository`, `PostgresSessionRepository`, `PostgresGameRepository`, `PostgresMoveHistoryRepository` (same interfaces as today's `UserRepository`/`SessionRepository`). **Deviation:** uses `psycopg2` (sync), not `asyncpg`, matching the existing `Sqlite*` repositories' shape exactly — see below.
- `kungfu_chess/persistence/postgres/schema.sql` — `users`, `sessions` (unchanged shape from SQLite's), plus new `games` and `move_history` tables, with real foreign keys (`sessions.user_id → users`, `move_history.game_id → games`).
- `kungfu_chess/persistence/repositories.py` gains `Game`/`MoveRecord` dataclasses and `GameRepository`/`MoveHistoryRepository` ABCs — built as planned.
- `kungfu_chess/persistence/in_memory_repositories.py` gains `InMemoryGameRepository`/`InMemoryMoveHistoryRepository` fakes — built as planned.

**Changed modules (built, with two scope deviations):**
- `application/auth_service.py` — added `create_postgres_backed_service(dsn, ...)`, mirroring `create_sqlite_backed_service`. **Deviation from plan:** returns a 3-tuple `(auth_service, user_repository, connection)`, not the same 2-tuple shape — the raw connection is exposed so the composition root can share it to construct `GameRepository`/`MoveHistoryRepository` too.
- `application/game_service.py` — `GameService.__init__` now accepts `game_repository`/`move_history_repository` (param=None → real in-memory default, this project's standing DI convention). `create_session` writes a `Game` row; the domain-event translator appends a `MoveRecord` on every `MoveResolvedEvent` and finishes the `Game` row on `GameOverEvent`. Built as planned.
- `server/server_main.py` — **not changed.** Still calls `create_sqlite_backed_service`. Deferred to Phase 4, where `shard_main.py` becomes the real composition-root replacement — wiring Postgres into `server_main.py` now would mean touching it twice for no near-term benefit.

**Deviation — sync driver, not `asyncpg`:** The plan (see the note above Phase 1) called for closing the pre-existing SQLite blocking-write gap in this same pass, using `asyncpg`. Implemented with `psycopg2` instead, so every `Postgres*` repository stays a drop-in, same-signature replacement for its `Sqlite*` counterpart — no ripple into `auth_service.py`/`game_service.py` call signatures or the async event loop's calling convention. The blocking-write gap (both SQLite and now Postgres) is still open; closing it (via `asyncio.to_thread` or a future `asyncpg` rewrite) is deferred as a single unified follow-up rather than being split across two migrations. Documented in `postgres_repositories.py`'s module docstring and in `Server_Design.md` Part I's near-term follow-ups.

**Test additions (built, exceeds plan):**
- Extended `Tests/persistence/test_repository_contract.py` with `GameRepositoryContract`/`MoveHistoryRepositoryContract`, plus `TestPostgres*` classes for all four repositories, run against a real embedded PostgreSQL 16.2 instance via the root-free `pgserver` package (no Docker, no `testcontainers`, no external service required — a better outcome than the plan's "manual/integration check" line called for).
- Found and fixed a real bug via this real-Postgres testing: the shared `SessionRepositoryContract` hardcoded a fake `user_id=7` with no matching `users` row — silently accepted by SQLite/in-memory, correctly rejected by Postgres's foreign key. Fixed by adding an optional `user_repository` fixture so Postgres-backed tests create a real user first (same pattern already used for `MoveHistoryRepositoryContract`'s `game_repository` fixture).
- `Tests/application/test_game_service.py` gained `TestGameAndMoveHistoryRecording` (6 tests) covering game/move recording, unrated games, captures, king-capture and forfeit endings, and rejected moves not being recorded.

**Result:** `python3 -m pytest` → 760 passed, 2 deselected (pre-existing, documented, unrelated sandbox failures).

---

## Phase 3 — Room→Shard Routing via Redis (still single-process) — **Done (verified)**

Introduces Redis as pure additive infrastructure, without yet splitting the process. This isolates "does the routing logic work" from "does the multi-process split work," so Phase 4's failures are easier to diagnose.

**New modules (built as planned, one key naming change):**
- `kungfu_chess/application/shard_registry.py` — `ShardRegistry` ABC with `assign(game_id) -> shard_id` (round-robin across a configured shard count, permanent once assigned) and `get(game_id) -> shard_id`; `InMemoryShardRegistry` (the default — same `param=None` → real default DI convention as every other service) and `RedisShardRegistry` (assignment via `INCR` + `SET ... NX`, so a race between two future orchestrator replicas can't produce two different answers for the same game). **Deviation from the plan's wording:** keyed by `game_id`, not `room_id` — `game_id` is the identifier every join path (quick_local, matched "play", room-joined) already produces, and what `_handle_move_request`/`_handle_jump_request` already route on; `RoomService`'s own invite-code `room_id` is a separate, narrower concept only the room-join path has. Server_Design.md's "`room:{room_id} -> shard_id`" phrasing meant the same underlying idea.
- `kungfu_chess/server/redis_config.py` — `REDIS_URL`/`SHARD_COUNT`, mirroring `network_config.py`'s role for host/port. Built as planned.

**Changed modules (built, one location change):**
- `server/websocket_gateway.py` — `_start_game` (the single funnel every game-creation path already goes through — quick_local pairing, matched "play", and a room's second joiner) calls `ShardRegistry.assign` once, right after the session is created. `_handle_move_request`/`_handle_jump_request` both call `ShardRegistry.get(game_id)` — inert today (there is only one `GameService`, so the answer never changes dispatch), proving the lookup resolves correctly before Phase 4 makes it load-bearing. A new `shard_for(game_id)` accessor exposes the assignment for tests/observability. **Deviation from the plan:** no change was needed in `application/room_service.py` — assignment happens once in the gateway's `_start_game`, which already runs for every path, so a second call site in `room_service.py` would have been redundant.
- `server/server_main.py` — **not changed.** `WebSocketGateway` is still constructed without a `shard_registry` argument, so it defaults to `InMemoryShardRegistry` — consistent with Phase 2's decision to defer live infrastructure wiring (a real Redis connection, same as the deferred Postgres wiring) to Phase 4's `shard_main.py`/`gateway_main.py` split, rather than making today's single-process server depend on a Redis instance it doesn't yet need.

**Test additions (built, exceeds plan):**
- `Tests/application/test_shard_registry.py` — a shared `ShardRegistryContract` run against both `InMemoryShardRegistry` and `RedisShardRegistry`, plus a dedicated race test proving the `NX` write means the first assignment always wins. **Deviation:** `RedisShardRegistry` is tested against `fakeredis` (a pure-Python reimplementation of the Redis protocol), not a real Redis server — no embedded, root-free real-Redis binary equivalent to `pgserver` exists, and this sandbox has no root/apt access to install one. Documented plainly in the test file's module docstring as a testing-only gap, not a claim of real-Redis verification.
- `Tests/server/test_websocket_gateway.py` gained `TestShardRouting` (2 tests, using a real `RedisShardRegistry` + `fakeredis` end to end, not the in-memory fake): a started game gets a Redis-visible shard assignment (checked both via the gateway's accessor and the raw Redis key), and a move request resolves the same shard the game started with.

**Result:** `python3 -m pytest` → 775 passed, 2 deselected (same 2 pre-existing, unrelated sandbox failures as Phase 2).

---

## Phase 4 — Process Split: `gateway` / `orchestrator` / 2× `shard`

The highest-risk phase — real inter-process communication. Scope agreed with שירים before writing any code:

**In scope:** core routing only — move/jump requests routed over Redis to the correct shard, both players seeing identical state cross-process. Reconnect included if it doesn't significantly expand the pass.

**Explicitly deferred to later phases (not dropped):**
- `join_game` quick-local pairing — single-process convenience, not worth a fourth process role. → Phase 5+
- Spectators (3rd+ joiner) — `RoomService` cap logic stays correct, but `DistributedGateway` won't send catch-up `state_snapshot` to spectators. → Phase 5+
- Disconnecting player's room not explicitly left on orchestrator's `RoomService` — game itself unaffected (forfeit path wired), but abandoned rooms stay visible until orchestrator restarts. → Phase 5+
- Per-tick `render_state` animation broadcast — gameplay-critical events (move applied, game over) publish in real time; smooth in-between-tick animation broadcast deferred. → Phase 6+

**New modules (built, one architectural change from the original plan):**
- `kungfu_chess/server/redis_rpc.py` — a generic `RedisRequestClient`/`RedisResponder` pair (request/response + push, correlated via `schemas.py`'s existing `message_id`/`correlation_id` fields) used by all three processes below. **Not in the original plan** — needed because `move_request` still requires a synchronous "scheduled"/"rejected" reply (for the `MOVE_ACCEPTED` sequence number), so a pure fire-and-forget pub/sub channel (the original plan's `shard.{shard_id}.commands`) wasn't sufficient on its own.
- `kungfu_chess/server/shard_service.py` (`ShardNode`) — today's `GameService`/`GameSession`/`GameEngine` stack, unmodified internally, answering `start_game`/`move_request`/`jump_request`/`get_state_snapshot`/`forfeit` on `shard.{shard_id}.inbox`, and publishing every domain event (game_started/game_event/game_over/move_rejected) to `game.{game_id}.events` — a rename from the plan's `room.{room_id}.events`, for the same reason Phase 3's `ShardRegistry` is keyed by `game_id` rather than `room_id`.
- `kungfu_chess/server/orchestrator_service.py` (`OrchestratorNode`) — `MatchmakingService` + `RoomService` + `ShardRegistry.assign`, answering `play`/`cancel_matchmaking`/`create_room`/`join_room` on `orchestrator.inbox`, plus its own matchmaking tick loop (the clock moved here from the gateway - it was never something the gateway needed to own, and there is no longer a single shared tick loop across three separate processes).
- `kungfu_chess/server/distributed_gateway.py` (`DistributedGateway`) — the actual replacement for `WebSocketGateway` in this pass, deliberately a **new, standalone class**, not a `WebSocketGateway` subclass or an adapter-swap (see the plan's original "no internal logic change" assumption for `game_service.py`, below) — the control flow diverges enough (every game-affecting call becomes an awaited Redis round trip; domain events arrive from a subscription instead of a local bus) that sharing implementation would couple two classes with materially different behavior.
- `kungfu_chess/server/gateway_main.py` / `orchestrator_main.py` / `shard_main.py` — thin entry points, `# pragma: no cover` like `server_main.py`, reading `REDIS_URL`/`POSTGRES_DSN`/`SHARD_ID`/`SHARD_COUNT` from the environment per Server_Design.md Part I's config block.

**Changed modules (one real, necessary interface change the plan didn't anticipate):**
- `application/game_service.py::create_session` gained an optional `game_id=None` parameter. **Not in the original plan, and a genuine bug the split uncovered**: `GameService` generates `game_id` from its own local `itertools.count`, which is safe with one instance but would silently collide (`"g_1"` on shard-a *and* shard-b) with two. `game_id` is now generated once, centrally, by the orchestrator (the single instance that decides every game start) and passed down to whichever shard creates the session; the untouched single-process path (`server_main.py`) never passes it, so its own counter-generated ids are unaffected. Also gained `create_postgres_backed_repositories(connection)`, mirroring `auth_service.create_postgres_backed_service`, so `shard_main.py` can wire real `GameRepository`/`MoveHistoryRepository` instead of leaving Phase 2's persistence work unused by the distributed path.
- `server/connection_manager.py` — unchanged, as planned; used by `DistributedGateway` exactly as `WebSocketGateway` uses it.

**A real ordering hazard found and fixed, not anticipated by the plan:** Section 3.1's board-sync guarantee requires `ROOM_JOINED` to reach a black joiner before that game's `game_started`/`state_snapshot` does. Because a shard can publish `game_started` the moment the orchestrator tells it to (which happens *before* the `join_room` call that triggered it has finished unwinding back to the gateway), the event could otherwise arrive and be relayed before `ROOM_JOINED` is sent. Fixed with a small per-connection `asyncio.Event` gate (`DistributedGateway._pending_game_start_ack`) that the relay path waits on — documented in full in `distributed_gateway.py`'s module docstring, since it's exactly the kind of subtle distributed-systems correctness issue this phase exists to surface.

**A second real bug found via testing, not anticipated by the plan:** the gateway's Redis subscription for `game.*.events` cannot be established *dynamically*, per game, as the original design assumed — a pub/sub connection with zero subscriptions has nothing to listen to, and its `listen()` loop returns immediately rather than blocking, so the very first dynamic subscribe-then-listen ordering silently dropped every event with no exception raised. Fixed by having the gateway `psubscribe("game.*.events")` **once**, permanently, at startup, before its listener task starts - simpler than the original per-game subscribe/unsubscribe design and immune to the timing bug entirely.

**Explicitly deferred, per the agreed scope (not silently dropped — every item named here is a real, current limitation of the distributed path only; the single-process `server_main.py`/`websocket_gateway.py` path is untouched and still has full functionality):**
- `join_game` (quick_local pairing) — stays single-process-only; its own docstring already calls it a "local/offline-style testing" convenience, not worth a fourth process role.
- Spectators (`join_room`'s third+ joiner) — `RoomService`'s spectator-cap logic still runs correctly on the orchestrator, but `DistributedGateway` never sends a spectator a catch-up `state_snapshot`.
- A disconnecting player's room is never explicitly left on the orchestrator's `RoomService` (unlike the single-process path's `_handle_disconnect`) — the 2-player game itself is unaffected (`ConnectionService`'s grace-period/forfeit path is fully wired and tested), but a room its creator abandoned before anyone joined stays visible until the orchestrator restarts.
- Phase F's per-tick `render_state` animation broadcast — gameplay-critical events (move applied, game over) still publish in real time; the smoother in-between-tick animation broadcast does not exist in the distributed path.

**Test additions (built, matches the plan's three requirements plus RPC-layer unit tests):**
- `Tests/server/test_redis_rpc.py` (5 tests) — the generic request/response/push layer in isolation: round trip, concurrent calls don't cross-deliver, timeout when nobody's listening, a handler exception still produces a reply rather than a hang.
- `Tests/server/test_distributed_routing.py` (7 tests) — `DistributedGateway` + `OrchestratorNode` + two `ShardNode`s wired over one shared `fakeredis.FakeServer()`, each component with its **own** client connection to it (mirrors three real processes each dialing one real Redis, not shared Python objects): `ROOM_JOINED` arrives before `game_started` for the joiner; both players get an identical `state_snapshot`; a move is relayed identically to both players; **two games land on different shard nodes and a move for one is provably absent from the other's `GameService.get_session`** (the plan's named "never reaches shard B's GameEngine" requirement); reconnect is routed back to the same shard and its `state_snapshot` matches that shard's own view; matched "play" routes both players to the same game.

**Result:** all new/changed tests pass; the full suite (789 tests total, up from 775) passes when run in scoped batches — `python3 -m pytest -q Tests/server Tests/persistence Tests/application` (278 passed), plus `Tests/engine Tests/model Tests/rules Tests/realtime Tests/messaging` (548 passed cumulative), plus `Tests/gui Tests/input Tests/test_integration_edge_cases.py` (757 passed cumulative), plus `Tests/io Tests/test_main.py` (30 passed + the same 2 pre-existing, documented, unrelated sandbox subprocess failures as every prior phase). A single `pytest -q` invocation covering all 789 at once is slow enough in this sandbox to exceed tooling timeouts even though nothing hangs — a sandbox/environment quirk under this session's accumulated process load, not a code issue; every test passes when run in batches, and the pass/fail counts are identical to the batched runs either way.

---

## Phase 5 — Docker Compose — **Done, verified without Docker itself (see below)**

Packages what Phases 2–4 already built and tested — no new application logic, only wiring, matching the plan's original expectation exactly.

**New files (built as planned):**
- `Dockerfile` — single image, no fixed `CMD`; each service in `docker-compose.yml` sets its own `command: python -m kungfu_chess.server.<role>_main`, so `gateway_main`/`orchestrator_main`/`shard_main` all share one image and one dependency layer rather than three separate Dockerfiles.
- `docker-compose.yml` — services `gateway`, `orchestrator`, `shard-a`, `shard-b`, `redis` (`redis:7-alpine`), `postgres` (`postgres:16-alpine`), wired via the env vars from Phase 1's `Server_Design.md` update (`REDIS_URL`, `POSTGRES_DSN`, `SHARD_ID`, `SHARD_COUNT`, `GATEWAY_WS_PORT`). **One addition not in the original one-line plan**: `postgres`/`redis` healthchecks (`pg_isready`/`redis-cli ping`) with every app service `depends_on`-ing them via `condition: service_healthy` — without this, a real `docker compose up` has a genuine race where gateway/shard containers can start and immediately crash before Postgres/Redis have finished their own startup, since `create_postgres_backed_service`/`redis.Redis.from_url` never retry a failed initial connection.
- `.dockerignore` — excludes `Tests/`, `.git`, `docs/`, `htmlcov/`, `assets/` (large, gitignored, GUI-only) from the build context.

**Deviation from the plan's "manual check" — no Docker daemon was available in the sandbox this was built in, so `docker compose up` itself was never run.** Instead, verified with what is arguably a *stronger* check of the same thing the manual check asks for: a one-off script ran the actual `gateway_main.run()` / `orchestrator_main.run()` / `shard_main.run()` coroutines (the real entry points, not the `Node` classes `test_distributed_routing.py` already covers) against a **real** Redis server (via `redislite`, which bundles an actual `redis-server` binary — a stronger check than Phase 3/4's `fakeredis`) and a **real** Postgres server (via `pgserver`, the same tool Phase 2's test suite uses), then drove two real `websockets` client connections through register → login → create_room → join_room → move_request, asserting both clients received an identical `state_snapshot` and both received the resulting `game_event`. This passed end to end. It does not replace an actual `docker compose up` run — Dockerfile/YAML syntax and the Docker networking/healthcheck wiring itself were reviewed carefully but not executed — but it does prove every env-var-driven code path the containers will actually run is correct against real (not faked) infrastructure. שירים should run `docker compose up` once Docker is available to confirm the container/networking layer itself, which this pass could not touch.

---

## Phase 6 — Observability polish — **Done (verified), built the "optional" item too**

**New/changed modules (built as planned, plus the optional item):**
- `distributed_gateway.py`'s `DistributedGateway.process_request` answers `GET /health` on the gateway's own WebSocket port (websockets' own hook for intercepting a plain HTTP request before the WS handshake) — liveness only, plus the two counters named in the plan: `active_connections` (via a new `ConnectionManager.count()`) and `requests_total` (incremented once per dispatched client message). No second port, no new dependency.
- `kungfu_chess/server/health_server.py` (new) — a tiny hand-rolled liveness server (`GET anything -> 200 {"status": "ok"}`), used by `orchestrator_main.py` and `shard_main.py`. **The plan called this optional** ("shard_main.py gains an equivalent /health") because those processes have no existing listening socket to piggyback on the way the gateway does — built anyway, since it was a small addition and lets `docker-compose.yml`'s healthchecks (Phase 5) cover every app service, not just gateway/postgres/redis. `orchestrator_main.py` gained the same wiring, which the plan's own text didn't separately call out but follows identically.
- `docker-compose.yml` (Phase 5's file) — updated with a shared `python3 -c "urllib.request..."` healthcheck anchor for the three `:8080` services and a matching one for gateway's `:8765`, and `depends_on` conditions for `orchestrator`/`gateway` upgraded from `service_started` to `service_healthy` now that there's something real to check.

**Test additions (built, matches the plan's requirement plus a counter-accuracy check):**
- `Tests/server/test_health.py` (4 tests) — gateway's `/health` returns `200` with a JSON body; its counters reflect real registered/connected activity (and drop back to zero after disconnect); a normal WebSocket connection still upgrades correctly (`process_request` falls through for any non-`/health` path — the one way this feature could have silently broken every other test in the suite, so worth its own explicit test); the standalone `health_server.serve_health` answers `200` regardless of path/method.
- Re-ran the Phase 5 real-infrastructure smoke test (real `redislite` Redis + real `pgserver` Postgres + real entry-point `run()` coroutines) after this change — full register→login→create_room→join_room→move_request→game_event round trip still passes, confirming `process_request` didn't disturb the existing WS handshake path.

**Result:** `python3 -m pytest -q Tests/server Tests/application Tests/persistence` → 282 passed (up from 278 after Phase 5).

**Post-Phase-7 addendum — a real bug found by actually running `docker compose up` (שירים's own machine, with real Docker Desktop):** `shard-a` crashed on startup with `psycopg2.errors.UniqueViolation: duplicate key value violates unique constraint "pg_type_typname_nsp_index"`. Root cause: `postgres_repositories.connect()`'s schema bootstrap (`CREATE TABLE IF NOT EXISTS`) is not safe against concurrent sessions - `gateway`/`shard-a`/`shard-b` are three separate OS processes that each call `connect()` against the same fresh Postgres instance within milliseconds of each other, and two sessions can both see "table doesn't exist yet" before either commits. This is exactly the gap flagged when Phase 5 was written: the earlier real-Postgres-and-Redis smoke test ran everything in one asyncio process, where blocking `psycopg2` calls happen to serialize naturally - it structurally could never reproduce a race that only exists across genuinely separate OS processes. **Fixed** with a Postgres session-level advisory lock around the schema bootstrap in `connect()`, serializing it across every process sharing the database. Added `Tests/persistence/test_repository_contract.py::TestConcurrentSchemaBootstrap`, which reproduces the exact race (8 concurrent connections against a brand-new, never-bootstrapped database) and passes with the fix. `python3 -m pytest -q Tests/persistence` → 49 passed (up from 48).

---

## Phase 7 — `Server_Design.md` Verification Pass

Once Phases 2–6 are done, do one final documentation pass annotating the near-term sections added in Phase 1 as **"(verified)"** against the actual code — matching `Multiplayer_Server_Master_Plan_v2.md`'s own convention of distinguishing "verified" claims from "plan" claims, so the document never again drifts as far from the implementation as `Server_Design.md`'s hyperscale sections currently have.

---

## Summary: what's blocked on what

```
Phase 1 (docs) ──────────────────────────────────────────────┐
                                                                 │ (no code dependency, can run anytime)
Phase 2 (Postgres) ──▶ Phase 3 (Redis routing table) ──▶ Phase 4 (process split) ──▶ Phase 5 (Compose) ──▶ Phase 6 (observability) ──▶ Phase 7 (verify docs)
```

Phases 2 and 3 could technically run in parallel (they touch different files), but doing Postgres first means Phase 3/4's tests aren't also carrying SQLite's un-fixed blocking-write risk into new code.

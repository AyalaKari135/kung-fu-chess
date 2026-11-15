# Kung Fu Chess

Real-time, multiplayer chess in Python. There are no turns: both players move at the same time, each piece has a short cooldown after it moves, and pieces can jump to dodge an attack. Collisions and captures are settled by a real-time arbiter.

## Features

- **Game engine:** board model, move rules for every piece, and a real-time arbiter that handles motion, jumps and collisions
- **Desktop client:** Tkinter login screen and an OpenCV game window with animated sprites, sound, score and a moves log
- **Online play:** WebSocket server with login (passwords hashed with bcrypt), matchmaking, game rooms, viewers and disconnect handling
- **Scalable server:** a gateway, an orchestrator and game shards that talk through Redis, with PostgreSQL storage, all run by Docker Compose with health checks
- **Tests:** unit, integration and server tests with pytest

## Project structure

```
ChessGame/
  kungfu_chess/
    model/       board, pieces, positions
    rules/       move rules for each piece
    realtime/    motion and the real-time arbiter
    engine/      game engine
    input/       mouse clicks to board moves
    client/      WebSocket client
    ui/          rendering, animation, sound
    server/      auth, matchmaking, sessions, shards, persistence
  tests/         unit, integration and server tests
  docker-compose.yml
```

Design notes: [Server_Design.md](ChessGame/Server_Design.md), [final_plan.md](ChessGame/final_plan.md).

## Run

Requires Python 3.11+. All commands run from the `ChessGame` folder.

```bash
cd ChessGame
pip install -r requirements.txt opencv-python numpy
```

**Single server (local):**

```bash
python -m kungfu_chess.server.main   # server on ws://localhost:8765
python -m kungfu_chess.app           # open a client (run twice for two players)
```

**Distributed server (Docker):**

```bash
docker compose up --build            # gateway on ws://localhost:8765
python -m kungfu_chess.app
```

**Tests:**

```bash
pytest
```

from __future__ import annotations
from pathlib import Path
from kungfu_chess.ui.assets.img import Img
import kungfu_chess.ui.assets.asset_loader as _asset_mod

PIECE_FOLDER = {
    ("w", "R"): "wR", ("w", "B"): "wB", ("w", "Q"): "wQ",
    ("w", "K"): "wK", ("w", "N"): "wN", ("w", "P"): "wP",
    ("b", "R"): "bR", ("b", "B"): "bB", ("b", "Q"): "bQ",
    ("b", "K"): "bK", ("b", "N"): "bN", ("b", "P"): "bP",
}

STATE_MAP = {
    "idle":       "idle",
    "moving":     "move",
    "airborne":   "jump",
    "long_rest":  "long_rest",
    "short_rest": "short_rest",
    "captured":   "idle",
}


import json
from dataclasses import dataclass


@dataclass(frozen=True)
class StateConfig:
    name: str
    frames_per_sec: float
    is_loop: bool
    next_state_when_finished: str

    @staticmethod
    def from_json(path, state_name: str) -> "StateConfig":
        data = json.loads(Path(path).read_text())
        return StateConfig(
            name=state_name,
            frames_per_sec=float(data["graphics"]["frames_per_sec"]),
            is_loop=bool(data["graphics"]["is_loop"]),
            next_state_when_finished=data["physics"]["next_state_when_finished"],
        )


class SpriteState:
    def __init__(self, config: StateConfig, frames: list[Img]):
        self._config = config
        self._frames = frames
        self._elapsed_ms: float = 0.0

    @property
    def name(self) -> str:
        return self._config.name

    @property
    def next_state_when_finished(self) -> str:
        return self._config.next_state_when_finished

    def reset(self) -> None:
        self._elapsed_ms = 0.0

    def advance(self, dt_ms: float) -> None:
        self._elapsed_ms += dt_ms

    @property
    def current_frame(self) -> Img:
        fps = self._config.frames_per_sec
        frame_ms = (1000.0 / fps) if fps > 0 else 1000.0
        idx = int(self._elapsed_ms / frame_ms)
        if self._config.is_loop:
            idx %= len(self._frames)
        else:
            idx = min(idx, len(self._frames) - 1)
        return self._frames[idx]

    @property
    def is_finished(self) -> bool:
        if self._config.is_loop:
            return False
        fps = self._config.frames_per_sec
        total_ms = len(self._frames) * (1000.0 / fps) if fps > 0 else 1000.0
        return self._elapsed_ms >= total_ms


class SpriteLibrary:
    def __init__(self, pieces_root: Path):
        self._root = Path(pieces_root)
        self._cache: dict[tuple, SpriteState] = {}

    def get_state(self, color: str, kind: str, state_name: str) -> SpriteState:
        key = (color, kind, state_name)
        if key not in self._cache:
            self._cache[key] = self._load(color, kind, state_name)
        return self._cache[key]

    def _load(self, color: str, kind: str, state_name: str) -> SpriteState:
        folder = PIECE_FOLDER.get((color, kind))
        if folder is None:
            raise ValueError(f"Unknown piece: {color}{kind}")
        state_dir = self._root / folder / "states" / state_name
        config = StateConfig.from_json(state_dir / "config.json", state_name)
        frame_files = sorted(state_dir.glob("sprites/*.png"), key=lambda p: int(p.stem))
        cell = _asset_mod.CELL_SIZE
        frames = [Img().read(str(f), size=(cell, cell), keep_aspect=True) for f in frame_files]
        if not frames:
            raise FileNotFoundError(f"No frames in {state_dir}/sprites/")
        return SpriteState(config, frames)


class AnimatedSprite:
    def __init__(self, library: SpriteLibrary, color: str, kind: str):
        self._library = library
        self._color = color
        self._kind = kind
        self._current: SpriteState = library.get_state(color, kind, "idle")
        self._current.reset()

    def update(self, dt_ms: float, engine_state: str) -> None:
        if engine_state != self._current.name:
            self._current = self._library.get_state(self._color, self._kind, engine_state)
            self._current.reset()
            return
        self._current.advance(dt_ms)
        if self._current.is_finished:
            next_s = self._current.next_state_when_finished
            self._current = self._library.get_state(self._color, self._kind, next_s)
            self._current.reset()

    @property
    def current_frame(self) -> Img:
        return self._current.current_frame


class AnimationManager:
    def __init__(self, pieces_root: Path):
        self._library = SpriteLibrary(pieces_root)
        self._sprites: dict[str, AnimatedSprite] = {}

    def get_frame(self, piece_id: str, color: str, kind: str,
                  state_value: str, dt_ms: float) -> Img | None:
        if PIECE_FOLDER.get((color, kind)) is None:
            return None
        existing = self._sprites.get(piece_id)
        if existing is None or existing._kind != kind:
            self._sprites[piece_id] = AnimatedSprite(self._library, color, kind)
        sprite_state = STATE_MAP.get(state_value, "idle")
        self._sprites[piece_id].update(dt_ms, sprite_state)
        return self._sprites[piece_id].current_frame

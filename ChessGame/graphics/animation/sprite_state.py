from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
from graphics.core.img import Img


@dataclass(frozen=True)
class StateConfig:
    name: str
    frames_per_sec: float
    is_loop: bool
    next_state_when_finished: str

    @staticmethod
    def from_json(path: Path, state_name: str) -> StateConfig:
        data = json.loads(path.read_text())
        return StateConfig(
            name=state_name,
            frames_per_sec=float(data["graphics"]["frames_per_sec"]),
            is_loop=bool(data["graphics"]["is_loop"]),
            next_state_when_finished=data["physics"]["next_state_when_finished"],
        )


class SpriteState:
    """One playable animation state. Owns its frame list and playback clock."""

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
        frame_duration_ms = (1000.0 / fps) if fps > 0 else 1000.0
        idx = int(self._elapsed_ms / frame_duration_ms)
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

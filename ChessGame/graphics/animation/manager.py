from __future__ import annotations
from pathlib import Path
from graphics.core.img import Img
from graphics.animation.sprite_library import SpriteLibrary, PIECE_FOLDER
from graphics.animation.sprite_state import SpriteState

STATE_MAP = {
    "idle":        "idle",
    "moving":      "move",
    "airborne":    "jump",
    "long_rest":   "long_rest",
    "short_rest":  "short_rest",
    "captured":    "idle",
}


class AnimatedSprite:
    """Per-piece driver. Holds one current SpriteState, transitions via SpriteLibrary."""

    def __init__(self, library: SpriteLibrary, color: str, kind: str):
        self._library = library
        self._color = color
        self._kind = kind
        self._current: SpriteState = library.get_state(color, kind, "idle")
        self._current.reset()

    def update(self, dt_ms: float, engine_state: str) -> None:
        if engine_state != self._current.name:
            self._transition_to(engine_state)
            return
        self._current.advance(dt_ms)
        if self._current.is_finished:
            self._transition_to(self._current.next_state_when_finished)

    def _transition_to(self, state_name: str) -> None:
        self._current = self._library.get_state(self._color, self._kind, state_name)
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

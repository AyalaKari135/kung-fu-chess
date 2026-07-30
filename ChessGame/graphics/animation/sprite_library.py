from __future__ import annotations
from pathlib import Path
import graphics.core.asset_loader as _asset_mod
from graphics.core.img import Img
from graphics.animation.sprite_state import SpriteState, StateConfig

# Maps (color_value, kind_value) -> folder name under pieces_root
PIECE_FOLDER = {
    ("w", "R"): "wR", ("w", "B"): "wB", ("w", "Q"): "wQ",
    ("w", "K"): "wK", ("w", "N"): "wN", ("w", "P"): "wP",
    ("b", "R"): "bR", ("b", "B"): "bB", ("b", "Q"): "bQ",
    ("b", "K"): "bK", ("b", "N"): "bN", ("b", "P"): "bP",
}


class SpriteLibrary:
    """Strategy: single place that knows the on-disk asset layout.
    Swap pieces_root to retarget the entire UI to a different art set."""

    def __init__(self, pieces_root: Path):
        self._root = Path(pieces_root)
        self._cache: dict[tuple[str, str, str], SpriteState] = {}

    def get_state(self, color: str, kind: str, state_name: str) -> SpriteState:
        key = (color, kind, state_name)
        if key not in self._cache:
            self._cache[key] = self._load_state(color, kind, state_name)
        return self._cache[key]

    def _load_state(self, color: str, kind: str, state_name: str) -> SpriteState:
        folder = PIECE_FOLDER.get((color, kind))
        if folder is None:
            raise ValueError(f"Unknown piece: color={color} kind={kind}")
        state_dir = self._root / folder / "states" / state_name
        config = StateConfig.from_json(state_dir / "config.json", state_name)
        frame_files = sorted(state_dir.glob("sprites/*.png"), key=lambda p: int(p.stem))
        cell = _asset_mod.CELL_SIZE
        frames = [Img().read(str(f), size=(cell, cell), keep_aspect=True) for f in frame_files]
        if not frames:
            raise FileNotFoundError(f"No frames in {state_dir}/sprites/")
        return SpriteState(config, frames)

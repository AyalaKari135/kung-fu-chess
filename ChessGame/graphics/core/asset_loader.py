from __future__ import annotations
import json
import pathlib
from typing import Dict, List
from graphics.core.img import Img


# Board is 822x828 px for an 8x8 grid → ~102 px per cell.
# We read the actual board size at load time and compute cell size dynamically.
CELL_SIZE = 100  # default; overridden by AssetLoader.load() after reading board.png

# Maps (color_value, kind_value) from the logic model to the pieces folder name.
PIECE_FOLDER = {
    ("w", "R"): "wR", ("w", "B"): "wB", ("w", "Q"): "wQ",
    ("w", "K"): "wK", ("w", "N"): "wN", ("w", "P"): "wP",
    ("b", "R"): "bR", ("b", "B"): "bB", ("b", "Q"): "bQ",
    ("b", "K"): "bK", ("b", "N"): "bN", ("b", "P"): "bP",
}

# Maps PieceState values from the logic model to the state folder name.
STATE_FOLDER = {
    "idle":     "idle",
    "moving":   "move",
    "airborne": "jump",
    "captured": "idle",   # captured pieces are never drawn, fallback only
}

# Holds all sprite frames and config for one (piece, state) combination.
class StateAsset:
    def __init__(self, frames: List[Img], fps: float, is_loop: bool, next_state: str):
        self.frames = frames        # list of Img objects, pre-loaded and resized
        self.fps = fps
        self.is_loop = is_loop
        self.next_state = next_state  # state name to transition to when animation ends


# Loads every sprite and config.json from disk into memory.
# Call load() once at startup; never read from disk again after that.
class AssetLoader:
    def __init__(self, pieces_dir: str | pathlib.Path, board_path: str | pathlib.Path):
        self._pieces_dir = pathlib.Path(pieces_dir)
        self._board_path = pathlib.Path(board_path)
        # assets[(piece_folder, state_folder)] = StateAsset
        self.assets: Dict[tuple, StateAsset] = {}
        self.board_img: Img | None = None

    # Loads board image and all piece sprites. Must be called before rendering.
    def load(self, board_cols: int = 8) -> None:
        self.board_img = Img().read(self._board_path)
        import graphics.core.asset_loader as _mod
        from graphics.rendering.board_view import WINDOW_W, WINDOW_H
        LABEL_MARGIN = 60
        available = min(WINDOW_W, WINDOW_H) - LABEL_MARGIN * 2
        cell_size = available // board_cols
        _mod.CELL_SIZE = cell_size
        self.board_img.resize(cell_size * board_cols, cell_size * board_cols)
        for piece_folder in PIECE_FOLDER.values():
            piece_path = self._pieces_dir / piece_folder / "states"
            if not piece_path.exists():
                continue
            for state_path in piece_path.iterdir():
                if not state_path.is_dir():
                    continue
                self._load_state(piece_folder, state_path)

    # Loads all sprites and config for a single (piece, state) directory.
    def _load_state(self, piece_folder: str, state_path: pathlib.Path) -> None:
        state_name = state_path.name
        config_path = state_path / "config.json"
        sprites_path = state_path / "sprites"

        if not config_path.exists() or not sprites_path.exists():
            return

        with open(config_path, "r") as f:
            config = json.load(f)

        fps = config["graphics"]["frames_per_sec"]
        is_loop = config["graphics"]["is_loop"]
        next_state = config["physics"]["next_state_when_finished"]

        frame_files = sorted(sprites_path.glob("*.png"), key=lambda p: int(p.stem))
        frames = [
            Img().read(str(f), size=(CELL_SIZE, CELL_SIZE), keep_aspect=True)
            for f in frame_files
        ]

        if frames:
            self.assets[(piece_folder, state_name)] = StateAsset(frames, fps, is_loop, next_state)

    # Returns the StateAsset for a given piece and state, or None if not found.
    def get(self, piece_folder: str, state_name: str) -> StateAsset | None:
        return self.assets.get((piece_folder, state_name))

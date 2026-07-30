from __future__ import annotations
import ctypes as _ctypes
import time
import graphics.core.asset_loader as _asset_mod
from graphics.core.img import Img
from graphics.core.asset_loader import AssetLoader
from graphics.animation.manager import AnimationManager
from graphics.rendering.board_renderer import BoardRenderer
from graphics.rendering.piece_renderer import PieceRenderer
from graphics.rendering.overlay_renderer import OverlayRenderer
from graphics.rendering.theme import Theme, DEFAULT_THEME

_user32 = _ctypes.windll.user32
WINDOW_W = _user32.GetSystemMetrics(0)
WINDOW_H = _user32.GetSystemMetrics(1) - 60


class BoardView:
    def __init__(self, assets: AssetLoader, score_obs=None, moves_obs=None,
                 theme: Theme = DEFAULT_THEME,
                 black_name: str = "", white_name: str = ""):
        anim = AnimationManager(assets._pieces_dir)
        self._board   = BoardRenderer(assets, theme)
        self._pieces  = PieceRenderer(anim)
        self._overlay = OverlayRenderer(score_obs, moves_obs, theme,
                                        black_name=black_name, white_name=white_name)
        self.board_offset_x = 0
        self.board_offset_y = 0
        self.WINDOW_W = WINDOW_W
        self.WINDOW_H = WINDOW_H
        self._last_time: float = time.time()

    def render(self, snapshot, now: float) -> Img:
        dt_ms = (now - self._last_time) * 1000.0
        self._last_time = now
        self._pieces.set_dt(dt_ms)

        c = _asset_mod.CELL_SIZE
        self.board_offset_x = (WINDOW_W - snapshot.board_cols * c) // 2
        self.board_offset_y = (WINDOW_H - snapshot.board_rows * c) // 2
        ox, oy = self.board_offset_x, self.board_offset_y

        frame = self._board.fresh_frame(WINDOW_W, WINDOW_H, snapshot)
        self._pieces.draw(frame, snapshot, ox, oy)
        self._overlay.draw(frame, snapshot, ox, oy)
        self._board.draw_labels(frame, snapshot, ox, oy)
        return frame

    # Translates a screen pixel coordinate to the logic layer's pixel coordinate.
    def screen_to_logic(self, screen_x: int, screen_y: int) -> tuple:
        c = _asset_mod.CELL_SIZE
        scale = 100 / c
        logic_x = int((screen_x - self.board_offset_x) * scale)
        logic_y = int((screen_y - self.board_offset_y) * scale)
        return logic_x, logic_y

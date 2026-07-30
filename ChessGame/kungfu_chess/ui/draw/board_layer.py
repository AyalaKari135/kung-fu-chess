from __future__ import annotations
import numpy as np
import kungfu_chess.ui.assets.asset_loader as _asset_mod
from kungfu_chess.ui.assets.asset_loader import AssetLoader
from kungfu_chess.ui.assets.img import Img
from kungfu_chess.ui.draw.theme import Theme, DEFAULT_THEME


class BoardRenderer:
    def __init__(self, assets: AssetLoader, theme: Theme = DEFAULT_THEME):
        self._assets = assets
        self._theme = theme

    @property
    def _cell(self) -> int:
        return _asset_mod.CELL_SIZE

    def fresh_frame(self, window_w: int, window_h: int, snapshot) -> Img:
        canvas = Img.blank(window_w, window_h)
        canvas.img[:, :] = self._theme.bg_color
        ox = (window_w - snapshot.board_cols * self._cell) // 2
        oy = (window_h - snapshot.board_rows * self._cell) // 2
        if self._assets.board_img is not None:
            self._assets.board_img.draw_on(canvas, ox, oy)
        return canvas

    def draw_labels(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        c = self._cell
        cols = snapshot.board_cols
        rows = snapshot.board_rows
        t = self._theme
        letters = "abcdefgh"
        for col in range(cols):
            label = letters[col] if col < len(letters) else str(col)
            x = ox + col * c + c // 2 - 6
            canvas.put_text(label, x, oy - 10,            t.label_font, t.label_color, t.label_thick)
            canvas.put_text(label, x, oy + rows * c + 22, t.label_font, t.label_color, t.label_thick)
        for row in range(rows):
            label = str(rows - row)
            y = oy + row * c + c // 2 + 6
            canvas.put_text(label, ox - 22,           y, t.label_font, t.label_color, t.label_thick)
            canvas.put_text(label, ox + cols * c + 8, y, t.label_font, t.label_color, t.label_thick)

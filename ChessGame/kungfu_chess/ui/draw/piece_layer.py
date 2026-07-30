from __future__ import annotations
import numpy as np
import kungfu_chess.ui.assets.asset_loader as _asset_mod
from kungfu_chess.ui.assets.img import Img
from kungfu_chess.ui.animator import AnimationManager


class PieceRenderer:
    def __init__(self, anim: AnimationManager):
        self._anim = anim
        self._dt_ms: float = 16.0

    @property
    def _cell(self) -> int:
        return _asset_mod.CELL_SIZE

    def set_dt(self, dt_ms: float) -> None:
        self._dt_ms = dt_ms

    def draw(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        c = self._cell
        for piece in snapshot.pieces:
            if piece.state.value == "captured":
                continue
            sprite = self._anim.get_frame(
                piece.piece_id, piece.color.value, piece.kind.value,
                piece.state.value, self._dt_ms,
            )
            if sprite is None:
                continue
            px = ox + int(piece.visual_col * c)
            py = oy + int(piece.visual_row * c)
            sprite.draw_on(canvas, px, py)
            if piece.rest_fraction > 0.0:
                self._draw_rest_overlay(canvas, px, py, c, piece.rest_fraction)

    def _draw_rest_overlay(self, canvas: Img, px: int, py: int, c: int, fraction: float) -> None:
        filled_h = int(c * fraction)
        if filled_h <= 0:
            return
        overlay = np.zeros((filled_h, c, 4), dtype=np.uint8)
        overlay[:, :] = (30, 30, 200, 100)
        H, W = canvas.img.shape[:2]
        y1, y2 = max(py + c - filled_h, 0), min(py + c, H)
        x1, x2 = px, min(px + c, W)
        if y2 <= y1 or x2 <= x1:
            return
        src = overlay[:y2 - y1, :x2 - x1]
        roi = canvas.img[y1:y2, x1:x2]
        alpha = src[:, :, 3:4] / 255.0
        for ch in range(3):
            roi[:, :, ch] = ((1 - alpha[:, :, 0]) * roi[:, :, ch] + alpha[:, :, 0] * src[:, :, ch]).astype(np.uint8)
        canvas.img[y1:y2, x1:x2] = roi

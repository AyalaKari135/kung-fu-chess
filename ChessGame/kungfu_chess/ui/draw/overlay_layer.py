from __future__ import annotations
import numpy as np
import kungfu_chess.ui.assets.asset_loader as _asset_mod
from kungfu_chess.ui.assets.img import Img
from kungfu_chess.ui.draw.theme import Theme, DEFAULT_THEME


class OverlayRenderer:
    def __init__(self, score_obs=None, moves_obs=None, theme: Theme = DEFAULT_THEME,
                 black_name: str = "", white_name: str = ""):
        self._score = score_obs
        self._moves = moves_obs
        self._theme = theme
        self._black_name = black_name or "Player 1"
        self._white_name = white_name or "Player 2"

    @property
    def _cell(self) -> int:
        return _asset_mod.CELL_SIZE

    def draw(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        self._draw_selection(canvas, snapshot, ox, oy)
        if self._score or self._moves:
            self._draw_panels(canvas, snapshot, ox, oy)
        if snapshot.game_over:
            self._draw_game_over(canvas, snapshot, ox, oy)

    def _draw_selection(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        if snapshot.selected_cell is None:
            return
        t = self._theme
        c = self._cell
        row, col = snapshot.selected_cell
        overlay = Img.blank(c, c)
        overlay.img[:, :] = t.selection_color
        b = t.selection_border_px
        overlay.img[:b,  :] = t.selection_border
        overlay.img[-b:, :] = t.selection_border
        overlay.img[:,  :b] = t.selection_border
        overlay.img[:, -b:] = t.selection_border
        overlay.draw_on(canvas, ox + col * c, oy + row * c)

    def _draw_panels(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        c = self._cell
        board_w = snapshot.board_cols * c
        H, W = canvas.img.shape[:2]
        panel_w = max(ox - 30, 120)
        self._draw_panel(canvas, 0, 0, panel_w, H, self._black_name, "Black", "b")
        right_x = ox + board_w + 30
        right_w = max(W - right_x, 120)
        self._draw_panel(canvas, right_x, 0, right_w, H, self._white_name, "White", "w")

    def _draw_panel(self, canvas: Img, px: int, py: int, pw: int, ph: int,
                    player_name: str, side_label: str, color_key: str) -> None:
        t = self._theme
        H, W = canvas.img.shape[:2]
        x2 = min(px + pw, W)
        y2 = min(py + ph, H)
        if x2 <= px or y2 <= py:
            return
        canvas.img[py:y2, px:x2, :3] = (canvas.img[py:y2, px:x2, :3] * t.panel_bg_dim).astype(np.uint8)
        cx = px + (x2 - px) // 2
        lw = x2 - px - 16
        tw = self._text_width(player_name, t.player_name_font)
        canvas.put_text(player_name, cx - tw // 2, py + 28, t.player_name_font, t.player_name_color, t.player_name_thick)
        self._draw_divider(canvas, px + 8, py + 36, lw)
        canvas.put_text(side_label, px + 8, py + 56, t.panel_header_font, t.panel_header_color, 2)
        if self._score:
            score = self._score.score.get(color_key, 0)
            canvas.put_text("Score", px + 8, py + 80, t.panel_font, t.panel_text_color, t.panel_thick)
            canvas.put_text(str(score), px + 8, py + 102, t.score_big_font, t.panel_score_color, 2)
        self._draw_divider(canvas, px + 8, py + 115, lw)
        if self._moves:
            canvas.put_text("Moves", px + 8, py + 133, t.panel_font, t.panel_text_color, t.panel_thick)
            log = self._moves.log.get(color_key, [])
            for i, (ts, move) in enumerate(log[-t.panel_log_lines:]):
                y = py + 150 + i * 17
                if y + 14 > y2:
                    break
                canvas.put_text(f"{ts}  {move}", px + 8, y, t.panel_font, t.panel_text_color, t.panel_thick)

    def _draw_game_over(self, canvas: Img, snapshot, ox: int, oy: int) -> None:
        t = self._theme
        c = self._cell
        bw = snapshot.board_cols * c
        bh = snapshot.board_rows * c
        H, W = canvas.img.shape[:2]
        x1, y1 = ox, oy
        x2, y2 = min(ox + bw, W), min(oy + bh, H)
        canvas.img[y1:y2, x1:x2, :3] = (canvas.img[y1:y2, x1:x2, :3] * 0.40).astype(np.uint8)
        text = "GAME OVER"
        tw = self._text_width(text, t.game_over_font)
        cx = ox + bw // 2 - tw // 2
        cy = oy + bh // 2 + 20
        canvas.put_text(text, cx + 3, cy + 3, t.game_over_font, (0, 0, 0, 200), t.game_over_thick + 1)
        canvas.put_text(text, cx, cy, t.game_over_font, t.game_over_color, t.game_over_thick)

    def _draw_divider(self, canvas: Img, x: int, y: int, w: int) -> None:
        H, W = canvas.img.shape[:2]
        x2 = min(x + w, W)
        y2 = min(y + 2, H)
        if x2 > x and y2 > y:
            canvas.img[y:y2, x:x2, :3] = np.array(self._theme.divider_color, dtype=np.uint8)[:3]

    @staticmethod
    def _text_width(text: str, font_scale: float) -> int:
        return int(len(text) * 11 * font_scale)

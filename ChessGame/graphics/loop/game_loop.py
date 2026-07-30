from __future__ import annotations
import time
import cv2
import graphics.core.asset_loader as _asset_mod
from graphics.core.img import Img
from graphics.core.asset_loader import AssetLoader
from graphics.rendering.board_view import BoardView

WINDOW_NAME = "KungFu Chess"
TARGET_FPS = 60
FRAME_MS = int(1000 / TARGET_FPS)


class GameLoop:
    def __init__(self, engine, controller, assets: AssetLoader,
                 score_obs=None, moves_obs=None, observer: bool = False,
                 black_name: str = "", white_name: str = "", room_id: str = ""):
        self._engine = engine
        self._controller = controller
        self._renderer = BoardView(assets, score_obs, moves_obs,
                                   black_name=black_name, white_name=white_name)
        self._observer = observer
        self._black_name = black_name
        self._white_name = white_name
        self._room_id = room_id
        self._last_click: tuple | None = None

    def run(self) -> None:
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_AUTOSIZE)
        try:
            import ctypes
            self._hand_cursor = ctypes.windll.user32.LoadCursorW(0, 32649)  # IDC_HAND
            self._user32 = ctypes.windll.user32
        except Exception:
            self._hand_cursor = None
            self._user32 = None
        dummy = Img()
        dummy.set_mouse_callback(WINDOW_NAME, self._on_mouse)

        while Img.is_window_open(WINDOW_NAME):
            now = time.time()

            self._engine.wait(FRAME_MS)

            if self._last_click is not None and not self._observer:
                x, y = self._last_click
                logic_x, logic_y = self._renderer.screen_to_logic(x, y)
                self._controller.click(logic_x, logic_y)
                self._last_click = None

            selected = self._controller.selected_cell
            snapshot = self._engine.snapshot(selected_cell=selected)
            frame = self._renderer.render(snapshot, now)
            frame.show_frame(WINDOW_NAME)

            key = Img.wait_key(1)
            if key == 27:
                break

            elapsed_ms = int((time.time() - now) * 1000)
            sleep_ms = max(1, FRAME_MS - elapsed_ms)
            time.sleep(sleep_ms / 1000)

        cv2.destroyAllWindows()

    def _on_mouse(self, event: int, x: int, y: int, flags: int, param) -> None:
        if self._hand_cursor and self._user32:
            self._user32.SetCursor(self._hand_cursor)
        if event == cv2.EVENT_LBUTTONDOWN:
            self._last_click = (x, y)

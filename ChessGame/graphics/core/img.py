from __future__ import annotations
import pathlib
import cv2
import numpy as np


# The only file in the project that imports OpenCV directly.
# All drawing operations in the rest of the UI must go through this class.
class Img:
    def __init__(self):
        self.img = None

    # Loads an image from disk and optionally resizes it.
    def read(self, path: str | pathlib.Path,
             size: tuple | None = None,
             keep_aspect: bool = False,
             interpolation: int = cv2.INTER_AREA) -> "Img":
        path = str(path)
        buf = np.fromfile(path, dtype=np.uint8)
        self.img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if self.img is None:
            raise FileNotFoundError(f"Cannot load image: {path}")
        if size is not None:
            target_w, target_h = size
            h, w = self.img.shape[:2]
            if keep_aspect:
                scale = min(target_w / w, target_h / h)
                new_w, new_h = int(w * scale), int(h * scale)
            else:
                new_w, new_h = target_w, target_h
            self.img = cv2.resize(self.img, (new_w, new_h), interpolation=interpolation)
        return self

    # Creates a blank BGRA canvas of the given size.
    @staticmethod
    def blank(width: int, height: int) -> "Img":
        canvas = Img()
        canvas.img = np.zeros((height, width, 4), dtype=np.uint8)
        return canvas

    # Returns a deep copy of this image so the original is never mutated.
    def copy(self) -> "Img":
        result = Img()
        result.img = self.img.copy()
        return result

    # Resizes this image in-place and returns self for chaining.
    def resize(self, width: int, height: int,
               interpolation: int = cv2.INTER_AREA) -> "Img":
        self.img = cv2.resize(self.img, (width, height), interpolation=interpolation)
        return self

    # Draws self onto other_img at pixel position (x, y), respecting alpha transparency.
    def draw_on(self, other_img: "Img", x: int, y: int) -> None:
        if self.img is None or other_img.img is None:
            raise ValueError("Both images must be loaded before drawing.")

        # Normalise channel counts so both images are BGRA.
        src = self._to_bgra()
        dst = other_img._to_bgra()
        other_img.img = dst

        h, w = src.shape[:2]
        H, W = dst.shape[:2]

        # Clip to canvas bounds instead of raising — partial draws are fine.
        x1, y1 = max(x, 0), max(y, 0)
        x2, y2 = min(x + w, W), min(y + h, H)
        if x2 <= x1 or y2 <= y1:
            return

        src_crop = src[y1 - y:y2 - y, x1 - x:x2 - x]
        roi = other_img.img[y1:y2, x1:x2]

        b, g, r, a = cv2.split(src_crop)
        mask = a / 255.0
        for c in range(3):
            roi[..., c] = ((1 - mask) * roi[..., c] + mask * src_crop[..., c]).astype(np.uint8)
        roi[..., 3] = np.maximum(roi[..., 3], a)
        other_img.img[y1:y2, x1:x2] = roi

    # Writes text onto this image at pixel position (x, y).
    def put_text(self, txt: str, x: int, y: int, font_size: float,
                 color: tuple = (255, 255, 255, 255), thickness: int = 1) -> None:
        if self.img is None:
            raise ValueError("Image not loaded.")
        cv2.putText(self.img, txt, (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX, font_size,
                    color, thickness, cv2.LINE_AA)

    # Shows the image in a window and blocks until a key is pressed (use only for debugging).
    def show(self) -> None:
        if self.img is None:
            raise ValueError("Image not loaded.")
        cv2.imshow("Image", self.img)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    # Displays this frame in the game window without blocking — used in the game loop.
    def show_frame(self, window_name: str = "KungFu Chess") -> None:
        if self.img is None:
            raise ValueError("Image not loaded.")
        display = self.img
        if display.shape[2] == 4:
            display = cv2.cvtColor(display, cv2.COLOR_BGRA2BGR)
        cv2.imshow(window_name, display)

    # Registers a mouse callback on the named window.
    def set_mouse_callback(self, window_name: str, callback) -> None:
        cv2.setMouseCallback(window_name, callback)

    # Returns True if the named window is still open.
    @staticmethod
    def is_window_open(window_name: str = "KungFu Chess") -> bool:
        return cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) >= 1

    # Pumps the OpenCV event queue; returns the key code pressed (or -1 if none).
    @staticmethod
    def wait_key(ms: int = 1) -> int:
        return cv2.waitKey(ms)

    # Converts self to BGRA (4 channels) and returns the numpy array.
    def _to_bgra(self) -> np.ndarray:
        if self.img.ndim == 2:
            return cv2.cvtColor(self.img, cv2.COLOR_GRAY2BGRA)
        if self.img.shape[2] == 3:
            return cv2.cvtColor(self.img, cv2.COLOR_BGR2BGRA)
        return self.img.copy()

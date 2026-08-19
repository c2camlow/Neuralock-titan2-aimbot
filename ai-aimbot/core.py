import time
import threading
import ctypes
import numpy as np
import mss
from ultralytics import YOLO

from config import AimbotConfig
from input_handler import InputHandler


ctypes.windll.shcore.SetProcessDpiAwareness(2)


class AimbotEngine:
    def __init__(self, config: AimbotConfig, input_handler: InputHandler):
        self.config = config
        self.input = input_handler
        self.model: YOLO | None = None
        self._sct: mss.mss | None = None
        self._running = False
        self._thread: threading.Thread | None = None

        self.fps = 0.0
        self.detection_count = 0
        self.aiming = False
        self.status_callback = None
        self._trigger_cooldown = 0.0

    def load_model(self, path: str | None = None):
        p = path or self.config.model_path
        self.config.model_path = p
        self.model = YOLO(p)
        dummy = np.zeros((64, 64, 3), dtype=np.uint8)
        self.model.predict(dummy, verbose=False, device=self.config.device)

    def start(self):
        if self._running:
            return
        if self.model is None:
            raise RuntimeError("Load a model first")

        user32 = ctypes.windll.user32
        self.config.screen_width = user32.GetSystemMetrics(0)
        self.config.screen_height = user32.GetSystemMetrics(1)

        self._running = True
        self._sct = mss.mss()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None

    @property
    def running(self) -> bool:
        return self._running

    def _capture(self) -> np.ndarray:
        fov = self.config.fov
        left = self.config.screen_width // 2 - fov // 2
        top = self.config.screen_height // 2 - fov // 2
        region = {"left": left, "top": top, "width": fov, "height": fov}
        return np.array(self._sct.grab(region))[:, :, :3]

    def _detect(self, frame: np.ndarray) -> list[dict]:
        results = self.model.predict(
            frame,
            conf=self.config.confidence,
            classes=self.config.target_classes,
            verbose=False,
            device=self.config.device,
        )
        detections = []
        for r in results:
            for box in r.boxes:
                coords = box.xyxy[0].cpu().numpy()
                detections.append({
                    "x1": float(coords[0]), "y1": float(coords[1]),
                    "x2": float(coords[2]), "y2": float(coords[3]),
                    "conf": float(box.conf[0]),
                })
        return detections

    def _closest_target(self, detections: list[dict], cx: float, cy: float):
        best, best_dist = None, float("inf")
        for d in detections:
            tx = (d["x1"] + d["x2"]) / 2
            ty = d["y1"] + (d["y2"] - d["y1"]) * self.config.head_offset
            dist = ((tx - cx) ** 2 + (ty - cy) ** 2) ** 0.5
            if dist < best_dist:
                best_dist = dist
                best = (tx, ty, dist)
        return best

    def _loop(self):
        half_fov = self.config.fov / 2.0

        while self._running:
            t0 = time.perf_counter()

            frame = self._capture()
            detections = self._detect(frame)
            self.detection_count = len(detections)

            target = self._closest_target(detections, half_fov, half_fov)
            aim_held = self.input.is_aim_key_pressed(self.config.aim_key_code)
            self.aiming = aim_held and target is not None

            if target and aim_held:
                tx, ty, dist = target
                raw_dx = (tx - half_fov) * self.config.sensitivity
                raw_dy = (ty - half_fov) * self.config.sensitivity
                dx = raw_dx * self.config.smooth_factor
                dy = raw_dy * self.config.smooth_factor

                if self.config.use_titan:
                    self.input.titan_move(dx, dy, self.config.fov)
                elif self.config.use_vigem:
                    self.input.vigem_move(dx, dy, self.config.fov)
                else:
                    self.input.mouse_move(int(dx), int(dy))
            elif self.config.use_titan:
                self.input.titan_reset()
            elif self.config.use_vigem:
                self.input.vigem_reset()

            now = time.perf_counter()
            if self.config.triggerbot_enabled and target:
                _, _, dist = target
                if dist <= self.config.trigger_zone and now >= self._trigger_cooldown:
                    if self.config.trigger_delay > 0:
                        time.sleep(self.config.trigger_delay)
                    if self.config.use_titan:
                        self.input.titan_trigger()
                    elif self.config.use_vigem:
                        self.input.vigem_trigger()
                    else:
                        self.input.mouse_click()
                    self._trigger_cooldown = time.perf_counter() + 0.12

            elapsed = time.perf_counter() - t0
            self.fps = 1.0 / max(elapsed, 0.0001)

            if self.status_callback:
                self.status_callback(self.fps, self.detection_count, self.aiming)

"""YOLO detector/tracker adapter. Model loading is deliberately lazy."""

from __future__ import annotations

from dataclasses import dataclass
import os
import tempfile
from pathlib import Path

import cv2
import numpy as np

from config import TARGET_CLASSES


@dataclass
class Detection:
    track_id: int
    class_id: int
    label: str
    confidence: float
    bbox: tuple[int, int, int, int]


class MotionFilter:
    """Motion-guided filter using OpenCV background subtraction or frame differencing."""

    def __init__(self, threshold: float = 0.01, method: str = "bg_sub") -> None:
        self.threshold = threshold
        self.method = method
        self.subtractor = cv2.createBackgroundSubtractorMOG2(
            history=300, varThreshold=25, detectShadows=False
        )
        self.prev_gray: np.ndarray | None = None
        self.kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        self.frame_count = 0

    def check_motion(self, frame: np.ndarray) -> tuple[bool, float]:
        self.frame_count += 1
        # Always treat the first evaluated frame as a keyframe baseline
        if self.frame_count == 1:
            if self.method == "frame_diff":
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                self.prev_gray = cv2.GaussianBlur(gray, (21, 21), 0)
            elif self.subtractor is not None:
                self.subtractor.apply(frame)
            return True, 1.0

        if self.threshold <= 0.0:
            return True, 1.0

        h, w = frame.shape[:2]
        total_pixels = h * w
        if total_pixels == 0:
            return False, 0.0

        if self.method == "frame_diff":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)
            if self.prev_gray is None:
                self.prev_gray = gray
                return True, 1.0
            diff = cv2.absdiff(self.prev_gray, gray)
            _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            thresh = cv2.dilate(thresh, self.kernel, iterations=2)
            motion_pixels = cv2.countNonZero(thresh)
            self.prev_gray = gray
        else:  # "bg_sub" (MOG2 background subtraction)
            fg_mask = self.subtractor.apply(frame)
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, self.kernel)
            motion_pixels = cv2.countNonZero(fg_mask)

        motion_ratio = motion_pixels / total_pixels
        is_active = motion_ratio >= self.threshold
        return is_active, float(motion_ratio)


class YOLOTracker:
    def __init__(self, confidence: float, tracker: str = "bytetrack.yaml") -> None:
        # Keep Ultralytics settings/cache inside the project, which also avoids
        # failures on Windows profiles where AppData/Roaming is locked down.
        runtime_dir = Path(os.environ.get("SENTINEL_TEMP_DIR") or tempfile.gettempdir()) / "sentinel-runtime" / ".ultralytics"
        runtime_dir.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("YOLO_CONFIG_DIR", str(runtime_dir))
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("Ultralytics is not installed. Run: pip install -r requirements.txt") from exc
        self.model = YOLO("yolo11n.pt")
        self.confidence = confidence
        self.tracker = tracker

    def detect_and_track(self, frame) -> list[Detection]:
        result = self.model.track(frame, persist=True, tracker=self.tracker, conf=self.confidence,
                                  classes=list(TARGET_CLASSES), verbose=False, device="cpu")[0]
        if result.boxes is None or result.boxes.id is None:
            return []
        boxes = result.boxes.xyxy.cpu().numpy().astype(int)
        classes = result.boxes.cls.cpu().numpy().astype(int)
        scores = result.boxes.conf.cpu().numpy()
        ids = result.boxes.id.cpu().numpy().astype(int)
        return [Detection(int(track_id), int(cls), TARGET_CLASSES[int(cls)], float(score), tuple(box))
                for box, cls, score, track_id in zip(boxes, classes, scores, ids)]

"""Shared helpers for validation, time formatting and exports."""

import csv
import json
from pathlib import Path
from typing import Any



def ensure_directories(*directories: Path) -> None:
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


def format_timestamp(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def video_metadata(path: str | Path) -> dict[str, Any]:
    import cv2
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("OpenCV could not open this file as a video.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    if fps <= 0 or width <= 0 or height <= 0:
        raise ValueError("The video metadata is invalid or unsupported.")
    return {"fps": fps, "frame_count": frames, "width": width, "height": height,
            "duration": frames / fps if frames else 0}


def write_event_exports(events: list[dict], json_path: Path, csv_path: Path) -> None:
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(events, handle, indent=2)
    fields = ["event_id", "event_type", "start_time", "end_time", "object_id",
              "object_class", "roi", "duration_seconds", "confidence", "maximum_people"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(events)

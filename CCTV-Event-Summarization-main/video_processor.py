"""Video orchestration, annotation and structured export."""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np

from config import (
    DEFAULT_MOTION_METHOD,
    DEFAULT_MOTION_THRESHOLD,
    PERSON_CLASS,
    REFERENCE_SIZE,
    ROI_DEFINITIONS,
)
from detector import MotionFilter, YOLOTracker
from event_engine import EventEngine
from summarizer import index_keyframes
from tracker import TrackRegistry
from utils import ensure_directories, format_timestamp, video_metadata, write_event_exports


def _scaled_rois(width: int, height: int) -> dict[str, np.ndarray]:
    sx, sy = width / REFERENCE_SIZE[0], height / REFERENCE_SIZE[1]
    return {name: np.array([(int(x * sx), int(y * sy)) for x, y in points], np.int32)
            for name, points in ROI_DEFINITIONS.items()}


def _inside(point: tuple[int, int], polygon: np.ndarray) -> bool:
    # OpenCV's Windows bindings reject numpy scalar coordinates as a Point2f.
    # Convert both values explicitly before calling into the native extension.
    safe_point = (float(point[0]), float(point[1]))
    return cv2.pointPolygonTest(np.ascontiguousarray(polygon, dtype=np.int32), safe_point, False) >= 0


def _draw(frame, rois, detections):
    for name, polygon in rois.items():
        color = (50, 180, 255) if name != "Restricted_Area" else (60, 60, 255)
        cv2.polylines(frame, [polygon], True, color, 2)
        x, y = polygon[0]
        cv2.putText(frame, name, (int(x), max(25, int(y) - 8)), cv2.FONT_HERSHEY_SIMPLEX, .55, color, 2)
    for d in detections:
        x1, y1, x2, y2 = d.bbox
        color = (60, 220, 80) if d.label == "person" else (255, 180, 30)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{d.label} #{d.track_id} {d.confidence:.2f}", (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, .5, color, 2)


def process_video(
    video_path: str | Path,
    output_dir: str | Path,
    confidence: float,
    loiter_seconds: float,
    crowd_threshold: int,
    frame_sample: int,
    progress=None,
    motion_threshold: float = DEFAULT_MOTION_THRESHOLD,
    motion_method: str = DEFAULT_MOTION_METHOD,
    min_keyframe_interval: float = 0.5,
) -> dict:
    def report(value: float, message: str) -> None:
        if progress:
            progress(min(max(value, 0.0), 1.0), message)

    output_dir = Path(output_dir)
    keyframes_dir = output_dir / "keyframes"
    ensure_directories(output_dir, keyframes_dir)
    report(0.01, "Reading video metadata")
    meta = video_metadata(video_path)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("OpenCV could not decode the uploaded video. Please upload a valid MP4, AVI, MOV, or MKV file.")
    out_path = output_dir / "annotated_video.mp4"
    writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), meta["fps"], (meta["width"], meta["height"]))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not create annotated MP4 output. Check write permissions and codec support.")

    report(0.04, "Loading YOLO detection, ByteTrack tracking and Motion Filter")
    model, registry = YOLOTracker(confidence), TrackRegistry()
    motion_filter = MotionFilter(threshold=motion_threshold, method=motion_method)
    engine, rois = EventEngine(loiter_seconds, crowd_threshold), _scaled_rois(meta["width"], meta["height"])

    report(0.07, "Preparing regions of interest and event rules")
    started, index, persons = time.perf_counter(), 0, set()
    displayed_detections = []
    keyframes: list[dict] = []
    last_keyframe_time = -999.0
    keyframes_evaluated = 0
    keyframes_passed = 0
    keyframes_bypassed = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        timestamp = index / meta["fps"]

        if index % frame_sample == 0:
            keyframes_evaluated += 1
            is_active_keyframe, motion_ratio = motion_filter.check_motion(frame)

            if is_active_keyframe:
                keyframes_passed += 1
                # Active keyframe: Run YOLO inference and tracking
                displayed_detections = model.detect_and_track(frame)
                counts = {name: 0 for name in rois}
                active_rois_this_frame: set[str] = set()
                for d in displayed_detections:
                    if d.class_id != PERSON_CLASS:
                        continue
                    persons.add(d.track_id)
                    x1, y1, x2, y2 = d.bbox
                    # Use the foot point (bottom-centre of bbox) instead of the
                    # centroid.  For a standing person this is the ground-contact
                    # point, which is the correct reference for ROI membership.
                    foot_pt = ((x1 + x2) // 2, y2)
                    state = registry.update(d.track_id, d.label, timestamp, foot_pt, d.confidence)
                    memberships = {
                        name for name, polygon in rois.items() if _inside(foot_pt, polygon)
                    }
                    for name in memberships:
                        counts[name] += 1
                        active_rois_this_frame.add(name)
                    # Suppress false entry events for objects already inside a
                    # region on their very first detection frame.  We initialise
                    # roi_membership silently so the engine sees no transition.
                    if len(state.trajectory) == 1:
                        state.roi_membership = set(memberships)
                    else:
                        engine.update_person(state, timestamp, memberships)
                engine.update_crowds(counts, timestamp)

                # Capture keyframe for semantic vector search
                if (timestamp - last_keyframe_time >= min_keyframe_interval) or len(keyframes) == 0:
                    kf_filename = f"keyframe_{len(keyframes):05d}.jpg"
                    kf_path = keyframes_dir / kf_filename
                    cv2.imwrite(str(kf_path), frame)
                    keyframes.append({
                        "keyframe_id": len(keyframes),
                        "frame_index": index,
                        "timestamp": round(timestamp, 2),
                        "start_time": format_timestamp(timestamp),
                        "image_path": str(kf_path),
                        "motion_ratio": round(motion_ratio, 4),
                        "detections": len(displayed_detections),
                        "labels": list({d.label for d in displayed_detections}),
                        # active_rois lists every ROI that contained at least one
                        # detection in this frame — used by the YOLO metadata filter
                        # in search_keyframes() to reject unrelated queries.
                        "active_rois": list(active_rois_this_frame),
                    })
                    last_keyframe_time = timestamp
            else:
                keyframes_bypassed += 1
                # Bypass YOLO inference on frames below motion threshold

        _draw(frame, rois, displayed_detections)
        writer.write(frame)
        index += 1
        if progress and index % 10 == 0:
            report(
                0.07 + 0.83 * index / max(meta["frame_count"], 1),
                f"Analysing frame {index:,} of {meta['frame_count']:,} · active keyframes: {keyframes_passed:,} (bypassed: {keyframes_bypassed:,})",
            )

    cap.release()
    writer.release()
    report(0.92, "Writing evidence-linked event log and annotated video")
    events = engine.finalize(index / meta["fps"])
    json_path, csv_path = output_dir / "events.json", output_dir / "events.csv"
    write_event_exports(events, json_path, csv_path)

    # Build semantic vector index with CLIP and FAISS
    report(0.95, "Building semantic vector index with CLIP (clip-ViT-B-32) and FAISS")
    search_index_info = index_keyframes(keyframes, output_dir)

    report(1.0, "Analysis complete")
    return {
        "events": events,
        "metadata": meta,
        "persons": len(persons),
        "maximum_crowd": engine.max_people,
        "processing_seconds": time.perf_counter() - started,
        "video": out_path,
        "json": json_path,
        "csv": csv_path,
        "keyframes": keyframes,
        "faiss_index": search_index_info.get("index_path"),
        "keyframes_meta": search_index_info.get("meta_path"),
        "vector_search_ready": search_index_info.get("ready", False),
        "motion_stats": {
            "evaluated": keyframes_evaluated,
            "passed": keyframes_passed,
            "bypassed": keyframes_bypassed,
            "saved_ratio": (keyframes_bypassed / keyframes_evaluated) if keyframes_evaluated > 0 else 0.0,
        },
    }
"""Analysis service: runs video_processor.py asynchronously in a thread pool."""
from __future__ import annotations

import asyncio
import sys
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Ensure project root is in sys.path
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend import storage

_executor = ThreadPoolExecutor(max_workers=2)

_progress_cache: dict[str, dict[str, Any]] = {}
_progress_lock = threading.Lock()
_cancelled: set[str] = set()


def cancel_analysis(analysis_id: str) -> None:
    with _progress_lock:
        _cancelled.add(analysis_id)


def _update_progress(analysis_id: str, value: float, message: str) -> None:
    with _progress_lock:
        _progress_cache[analysis_id] = {"progress": value, "stage": message}
    storage.update_job(analysis_id, {"progress": value, "stage": message})


def get_live_progress(analysis_id: str) -> dict[str, Any]:
    with _progress_lock:
        return _progress_cache.get(analysis_id, {})


def _run_analysis(analysis_id: str, video_path: str, output_dir: str, config: dict[str, Any], roi_config: list[dict]) -> None:
    """Synchronous video processing function executed in worker thread."""
    try:
        from video_processor import process_video

        storage.update_job(analysis_id, {
            "status": "processing",
            "progress": 0.02,
            "stage": "Initializing video stream and ROI polygons...",
        })
        from backend.sessions import get
        session = get(analysis_id)
        if session:
            session["status"] = "processing"

        def progress_cb(value: float, message: str) -> None:
            with _progress_lock:
                if analysis_id in _cancelled:
                    raise RuntimeError("Analysis session terminated by user.")
            _update_progress(analysis_id, value, message)

        result = process_video(
            video_path=Path(video_path),
            output_dir=Path(output_dir),
            confidence=config.get("confidence", 0.35),
            loiter_seconds=config.get("loiter_seconds", 20.0),
            crowd_threshold=config.get("crowd_threshold", 5),
            frame_sample=config.get("frame_sample", 1),
            progress=progress_cb,
            motion_threshold=config.get("motion_threshold", 0.01),
            motion_method=config.get("motion_method", "bg_sub"),
            roi_config=roi_config,
        )

        serializable_result = {
            "events": result.get("events", []),
            "metadata": result.get("metadata", {}),
            "persons": result.get("persons", 0),
            "maximum_crowd": result.get("maximum_crowd", 0),
            "processing_seconds": result.get("processing_seconds", 0.0),
            "video_path": str(result.get("video", "")),
            "json_path": str(result.get("json", "")),
            "csv_path": str(result.get("csv", "")),
            "faiss_index": result.get("faiss_index"),
            "keyframes_meta": result.get("keyframes_meta"),
            "vector_search_ready": result.get("vector_search_ready", False),
            "motion_stats": result.get("motion_stats", {}),
            "total_events": len(result.get("events", [])),
        }

        now_iso = datetime.now(timezone.utc).isoformat()
        storage.update_job(analysis_id, {
            "status": "completed",
            "progress": 1.0,
            "stage": "Analysis complete",
            "completed_at": now_iso,
            "result": serializable_result,
        })
        from backend.sessions import get
        session = get(analysis_id)
        if session:
            session["status"] = "completed"

        with _progress_lock:
            _progress_cache.pop(analysis_id, None)
            _cancelled.discard(analysis_id)

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        tb = traceback.format_exc()
        now_iso = datetime.now(timezone.utc).isoformat()
        storage.update_job(analysis_id, {
            "status": "failed",
            "progress": 0.0,
            "stage": "Analysis failed",
            "error": error_msg,
            "traceback": tb,
            "completed_at": now_iso,
        })
        from backend.sessions import get, delete, clear_failed_resources
        session = get(analysis_id)
        with _progress_lock:
            was_cancelled = analysis_id in _cancelled
        if was_cancelled:
            delete(analysis_id)
            storage.delete_job(analysis_id)
        elif session:
            clear_failed_resources(analysis_id)
        with _progress_lock:
            _progress_cache.pop(analysis_id, None)
            _cancelled.discard(analysis_id)


async def create_and_run_analysis(
    video_path: str,
    output_dir_base: str,
    config: dict[str, Any],
    video_id: str,
    video_filename: str,
    roi_config: list[dict] | None = None,
    session_id: str | None = None,
) -> str:
    """Create a persistent job record and launch asynchronous background execution."""
    analysis_id = session_id or str(uuid.uuid4())[:8]
    actual_output_dir = str(Path(output_dir_base) / "analysis")
    now_iso = datetime.now(timezone.utc).isoformat()

    job = {
        "analysis_id": analysis_id,
        "video_id": video_id,
        "video_filename": video_filename,
        "video_path": video_path,
        "output_dir": actual_output_dir,
        "config": config,
        "status": "queued",
        "progress": 0.0,
        "stage": "Queued for processing",
        "created_at": now_iso,
        "completed_at": None,
        "error": None,
        "result": None,
    }
    storage.set_job(analysis_id, job)

    loop = asyncio.get_event_loop()
    loop.run_in_executor(
        _executor,
        _run_analysis,
        analysis_id,
        video_path,
        actual_output_dir,
        config,
        roi_config or [],
    )

    return analysis_id


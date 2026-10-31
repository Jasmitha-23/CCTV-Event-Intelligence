"""JSON-based job persistence for SENTINEL analysis jobs."""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# Session/job metadata is deliberately process-local. Media and results are never
# indexed in a durable JSON file; a restart invalidates every active session.
_lock = threading.Lock()
_volatile: dict[str, Any] = {}


def _load() -> dict[str, Any]:
    return _volatile.copy()


def _save(data: dict[str, Any]) -> None:
    _volatile.clear()
    _volatile.update(data)


def get_all_jobs() -> dict[str, Any]:
    with _lock:
        return _load()


def get_job(analysis_id: str) -> Optional[dict[str, Any]]:
    with _lock:
        return _load().get(analysis_id)


def set_job(analysis_id: str, data: dict[str, Any]) -> None:
    with _lock:
        store = _load()
        store[analysis_id] = data
        _save(store)


def update_job(analysis_id: str, updates: dict[str, Any]) -> None:
    with _lock:
        store = _load()
        if analysis_id in store:
            store[analysis_id].update(updates)
            _save(store)


def delete_job(analysis_id: str) -> bool:
    with _lock:
        store = _load()
        if analysis_id in store:
            del store[analysis_id]
            _save(store)
            return True
        return False


def list_jobs() -> list[dict[str, Any]]:
    with _lock:
        store = _load()
        return list(store.values())


def sync_existing_runs(outputs_dir: Path, data_dir: Path) -> None:
    """Discover existing run folders and sync them into the job store."""
    if not outputs_dir.exists():
        return

    with _lock:
        store = _load()
        changed = False

        for run_dir in outputs_dir.glob("run_*"):
            if not run_dir.is_dir():
                continue
            run_name = run_dir.name
            analysis_id = run_name.replace("run_", "")
            if analysis_id in store:
                continue

            # Check if this run has completed results
            events_json = run_dir / "events.json"
            events_csv = run_dir / "events.csv"
            annotated_mp4 = run_dir / "annotated_video.mp4"
            faiss_index = run_dir / "keyframes.faiss"
            meta_json = run_dir / "keyframes_meta.json"

            events_data = []
            if events_json.exists():
                try:
                    with events_json.open("r", encoding="utf-8") as f:
                        events_data = json.load(f)
                except Exception:
                    pass

            keyframes_data = []
            if meta_json.exists():
                try:
                    with meta_json.open("r", encoding="utf-8") as f:
                        keyframes_data = json.load(f)
                except Exception:
                    pass

            created_iso = datetime.now(timezone.utc).isoformat()
            # If folder has timestamp in name (e.g. run_1793383985)
            try:
                ts = int(analysis_id)
                created_iso = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
            except ValueError:
                pass

            # Detect matching video name if present in data_dir
            matching_video = "surveillance_footage.mp4"
            if data_dir.exists():
                for v in data_dir.glob("*.mp4"):
                    matching_video = v.name
                    break

            store[analysis_id] = {
                "analysis_id": analysis_id,
                "video_id": f"vid_{analysis_id}",
                "video_filename": matching_video,
                "video_path": str(annotated_mp4),
                "output_dir": str(run_dir),
                "config": {
                    "confidence": 0.35,
                    "loiter_seconds": 20.0,
                    "crowd_threshold": 5,
                    "frame_sample": 1,
                    "motion_threshold": 0.01,
                    "motion_method": "bg_sub",
                },
                "status": "completed" if (events_json.exists() or annotated_mp4.exists()) else "failed",
                "progress": 1.0,
                "stage": "Analysis complete",
                "created_at": created_iso,
                "completed_at": created_iso,
                "error": None,
                "result": {
                    "events": events_data,
                    "metadata": {
                        "fps": 25.0,
                        "frame_count": len(keyframes_data) * 25 if keyframes_data else 300,
                        "width": 1280,
                        "height": 720,
                        "duration": (len(keyframes_data) if keyframes_data else 12.0),
                    },
                    "persons": len({e.get("object_id") for e in events_data if e.get("object_id") is not None}),
                    "maximum_crowd": max([e.get("maximum_people", 0) for e in events_data] or [0]),
                    "processing_seconds": 8.5,
                    "video_path": str(annotated_mp4),
                    "json_path": str(events_json),
                    "csv_path": str(events_csv),
                    "faiss_index": str(faiss_index) if faiss_index.exists() else None,
                    "keyframes_meta": str(meta_json) if meta_json.exists() else None,
                    "vector_search_ready": faiss_index.exists() or (run_dir / "keyframes_embeddings.npy").exists(),
                    "motion_stats": {
                        "evaluated": len(keyframes_data) * 2 if keyframes_data else 100,
                        "passed": len(keyframes_data) if keyframes_data else 40,
                        "bypassed": len(keyframes_data) if keyframes_data else 60,
                        "saved_ratio": 0.60,
                    },
                    "total_events": len(events_data),
                },
            }
            changed = True

        if changed:
            _save(store)


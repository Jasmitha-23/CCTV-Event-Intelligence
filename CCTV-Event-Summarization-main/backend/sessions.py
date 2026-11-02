"""Ephemeral, process-local session resources with TTL and shutdown cleanup."""
from __future__ import annotations

import atexit
import os
import shutil
import tempfile
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(os.environ.get("SENTINEL_TEMP_DIR") or tempfile.gettempdir()) / "sentinel-sessions"
TTL_SECONDS = int(os.environ.get("SENTINEL_SESSION_TTL", "3600"))
_sessions: dict[str, dict] = {}
_lock = threading.RLock()


def create() -> dict:
    sid = str(uuid.uuid4())
    path = Path(tempfile.mkdtemp(prefix=f"{sid}-", dir=_root()))
    record = {"session_id": sid, "path": path, "created": time.time(), "expires": time.time() + TTL_SECONDS,
              "status": "uploading", "roi": None}
    with _lock:
        _sessions[sid] = record
    return record


def _root() -> str:
    ROOT.mkdir(parents=True, exist_ok=True)
    return str(ROOT)


def get(sid: str) -> dict | None:
    expired_processing = False
    with _lock:
        record = _sessions.get(sid)
        if not record:
            return None
        if record["expires"] <= time.time():
            expired_processing = record.get("status") == "processing"
    if expired_processing:
        from backend.services.analysis_service import cancel_analysis
        cancel_analysis(sid)
        return None
    with _lock:
        record = _sessions.get(sid)
        if not record:
            return None
        if record["expires"] <= time.time():
            delete(sid)
            return None
        return record


def delete(sid: str) -> bool:
    with _lock:
        record = _sessions.get(sid)
    if not record:
        return False
    try:
        shutil.rmtree(record["path"])
    except FileNotFoundError:
        pass
    except OSError:
        # Keep the record so expiry cleanup can retry after active handles close.
        return False
    with _lock:
        _sessions.pop(sid, None)
    from backend import storage
    storage.delete_job(sid)
    return not record["path"].exists()


def clear_failed_resources(sid: str) -> bool:
    """Remove failed analysis artifacts but keep its error status queryable until TTL."""
    with _lock:
        record = _sessions.get(sid)
    if not record:
        return False
    try:
        shutil.rmtree(record["path"])
    except FileNotFoundError:
        pass
    except OSError:
        return False
    with _lock:
        current = _sessions.get(sid)
        if current is not record:
            return False
        record.update(status="failed", original=None, metadata=None, roi=None)
    return True


def cleanup_expired() -> None:
    now = time.time()
    with _lock:
        expired = [(sid, item.get("status")) for sid, item in _sessions.items() if item["expires"] <= now]
    for sid, status in expired:
        if status == "processing":
            from backend.services.analysis_service import cancel_analysis
            cancel_analysis(sid)
        else:
            delete(sid)


def cleanup_all() -> None:
    with _lock:
        ids = list(_sessions)
    for sid in ids:
        delete(sid)


def cleanup_stale_directories() -> None:
    """Remove crash leftovers older than the configured session TTL."""
    cutoff = time.time() - TTL_SECONDS
    try:
        for child in ROOT.iterdir():
            if child.is_dir() and child.stat().st_mtime < cutoff:
                shutil.rmtree(child, ignore_errors=True)
    except OSError:
        pass


def _janitor() -> None:
    while True:
        time.sleep(min(60, max(5, TTL_SECONDS // 10)))
        cleanup_expired()


threading.Thread(target=_janitor, name="sentinel-session-cleanup", daemon=True).start()
atexit.register(cleanup_all)

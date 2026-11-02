"""Process-local analysis metadata; never persist media or analysis history."""
from __future__ import annotations

import threading
from typing import Any

_lock = threading.RLock()
_jobs: dict[str, dict[str, Any]] = {}


def get_all_jobs() -> dict[str, Any]:
    with _lock:
        return dict(_jobs)


def get_job(analysis_id: str) -> dict[str, Any] | None:
    with _lock:
        return _jobs.get(analysis_id)


def set_job(analysis_id: str, data: dict[str, Any]) -> None:
    with _lock:
        _jobs[analysis_id] = data


def update_job(analysis_id: str, updates: dict[str, Any]) -> None:
    with _lock:
        if analysis_id in _jobs:
            _jobs[analysis_id].update(updates)


def delete_job(analysis_id: str) -> bool:
    with _lock:
        return _jobs.pop(analysis_id, None) is not None


def list_jobs() -> list[dict[str, Any]]:
    with _lock:
        return list(_jobs.values())

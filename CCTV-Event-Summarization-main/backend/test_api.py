"""Automated integration tests for SENTINEL FastAPI backend."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root():
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "operational"
    print("[OK] Root endpoint OK")


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["python_ok"] is True
    print(f"[OK] Health endpoint OK (YOLO: {data['yolo_available']}, CLIP: {data['clip_available']}, FAISS: {data['faiss_available']})")


def test_dashboard_overview():
    res = client.get("/api/dashboard/overview")
    assert res.status_code == 200
    data = res.json()
    assert "total_videos" in data
    assert "total_events" in data
    assert "system_status" in data
    print(f"[OK] Dashboard overview OK (Videos: {data['total_videos']}, Events: {data['total_events']})")


def test_list_analyses():
    res = client.get("/api/analyses")
    assert res.status_code == 200
    analyses = res.json()
    assert isinstance(analyses, list)
    print(f"[OK] List analyses OK (Found {len(analyses)} sessions)")


def test_list_videos():
    res = client.get("/api/videos")
    assert res.status_code == 200
    videos = res.json()
    assert isinstance(videos, list)
    print(f"[OK] List videos OK (Found {len(videos)} videos)")


if __name__ == "__main__":
    print("\n--- Running SENTINEL Backend Integration Tests ---")
    test_root()
    test_health()
    test_dashboard_overview()
    test_list_analyses()
    test_list_videos()
    print("--- All Backend Tests Passed Successfully ---\n")

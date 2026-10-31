"""Exports and file streaming endpoints (annotated video, json, csv, keyframe images)."""
from __future__ import annotations
import sys
from pathlib import Path
import os
import mimetypes

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend import storage

router = APIRouter()


@router.get("/sessions/{session_id}/video/original")
async def stream_original_video(session_id: str, request: Request):
    from backend.sessions import get
    session = get(session_id)
    if not session or not session.get("original"):
        raise HTTPException(404, "Session video not found or expired.")
    p = Path(session["original"])
    media_type = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    size = p.stat().st_size
    header = request.headers.get("range")
    if not header:
        return FileResponse(p, media_type=media_type, headers={"Accept-Ranges":"bytes"})
    try:
        unit, ranges = header.split("=", 1)
        start_s, end_s = ranges.split("-", 1)
        if unit != "bytes" or not start_s: raise ValueError
        start, end = int(start_s), min(int(end_s) if end_s else size - 1, size - 1)
        if start < 0 or end < start or start >= size: raise ValueError
    except ValueError:
        raise HTTPException(416, "Invalid byte range.", headers={"Content-Range":f"bytes */{size}"})
    length = end - start + 1
    def chunks():
        with p.open("rb") as f:
            f.seek(start); remaining = length
            while remaining:
                block = f.read(min(512 * 1024, remaining))
                if not block: break
                remaining -= len(block); yield block
    return StreamingResponse(chunks(), 206, headers={"Content-Range":f"bytes {start}-{end}/{size}", "Accept-Ranges":"bytes", "Content-Length":str(length), "Content-Type":media_type})


def _get_completed_job(analysis_id: str) -> dict:
    from backend.sessions import get
    if not get(analysis_id):
        raise HTTPException(status_code=404, detail="Analysis session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail=f"Analysis is currently '{job.get('status')}'.")
    return job


@router.get("/analyses/{analysis_id}/video")
async def stream_annotated_video(analysis_id: str, request: Request):
    """
    Stream annotated video with HTTP 206 partial content support so browser video players
    can seek forward/backward immediately when jumping to event timestamps.
    """
    job = _get_completed_job(analysis_id)
    output_dir = Path(job.get("output_dir", ""))
    video_path = Path(job.get("result", {}).get("video_path") or (output_dir / "annotated_video.mp4"))

    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Annotated video file not found on server.")

    file_size = video_path.stat().st_size
    range_header = request.headers.get("Range")

    if range_header:
        # Parse range header: "bytes=start-end"
        try:
            byte_range = range_header.replace("bytes=", "").split("-")
            start = int(byte_range[0])
            end = int(byte_range[1]) if byte_range[1] else file_size - 1
            start = max(0, start)
            end = min(file_size - 1, end)
            content_length = end - start + 1

            def iterfile():
                with video_path.open("rb") as f:
                    f.seek(start)
                    bytes_left = content_length
                    chunk_size = 1024 * 512  # 512KB chunks
                    while bytes_left > 0:
                        chunk = f.read(min(chunk_size, bytes_left))
                        if not chunk:
                            break
                        bytes_left -= len(chunk)
                        yield chunk

            headers = {
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(content_length),
                "Content-Type": "video/mp4",
            }
            return StreamingResponse(iterfile(), status_code=206, headers=headers)
        except Exception:
            pass

    return FileResponse(
        path=str(video_path),
        media_type="video/mp4",
        filename=f"sentinel_{analysis_id}_annotated.mp4",
        headers={"Accept-Ranges": "bytes"},
    )


@router.get("/analyses/{analysis_id}/export/json")
async def export_json(analysis_id: str):
    job = _get_completed_job(analysis_id)
    output_dir = Path(job.get("output_dir", ""))
    json_path = Path(job.get("result", {}).get("json_path") or (output_dir / "events.json"))

    if not json_path.exists():
        raise HTTPException(status_code=404, detail="Event JSON export file not found.")

    return FileResponse(
        path=str(json_path),
        media_type="application/json",
        filename=f"sentinel_{analysis_id}_events.json",
    )


@router.get("/analyses/{analysis_id}/export/csv")
async def export_csv(analysis_id: str):
    job = _get_completed_job(analysis_id)
    output_dir = Path(job.get("output_dir", ""))
    csv_path = Path(job.get("result", {}).get("csv_path") or (output_dir / "events.csv"))

    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="Event CSV export file not found.")

    return FileResponse(
        path=str(csv_path),
        media_type="text/csv",
        filename=f"sentinel_{analysis_id}_events.csv",
    )


@router.get("/analyses/{analysis_id}/keyframes/{filename}")
async def serve_keyframe(analysis_id: str, filename: str):
    """Safely serve an extracted keyframe image without path traversal."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid keyframe filename.")

    from backend.sessions import get
    if not get(analysis_id):
        raise HTTPException(status_code=404, detail="Analysis session not found or expired.")

    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")

    output_dir = Path(job.get("output_dir", ""))
    keyframe_path = output_dir / "keyframes" / filename

    if not keyframe_path.exists() or not keyframe_path.is_file():
        raise HTTPException(status_code=404, detail=f"Keyframe '{filename}' not found.")

    return FileResponse(path=str(keyframe_path), media_type="image/jpeg")


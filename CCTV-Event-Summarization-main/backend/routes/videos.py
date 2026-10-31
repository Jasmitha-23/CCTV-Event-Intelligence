"""Video upload and metadata endpoints."""
from __future__ import annotations
import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.schemas import UploadResponse, VideoMetadataResponse
from backend import storage

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2 GB


@router.post("/sessions")
async def create_session():
    from backend.sessions import create, TTL_SECONDS
    session = create()
    return {"session_id": session["session_id"], "expires_at": session["expires"], "ttl_seconds": TTL_SECONDS,
            "privacy": "Temporary processing session; backend cleanup runs on expiry and shutdown."}


@router.post("/sessions/{session_id}/upload")
async def upload_session_video(session_id: str, file: UploadFile = File(...)):
    from backend.sessions import get
    session = get(session_id)
    if not session:
        raise HTTPException(404, "Session not found or expired.")
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        from backend.sessions import delete
        delete(session_id)
        raise HTTPException(400, "Unsupported video format.")
    dest = session["path"] / f"original{suffix}"
    total = 0
    try:
        with dest.open("xb") as out:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_FILE_SIZE:
                    raise HTTPException(413, "Video exceeds maximum allowed size (2GB).")
                out.write(chunk)
        import cv2
        cap = cv2.VideoCapture(str(dest))
        if not cap.isOpened():
            raise HTTPException(422, "Backend could not decode this video.")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        ok, frame = cap.read()
        if ok:
            height, width = frame.shape[:2]
            cv2.imwrite(str(session["path"] / "reference.jpg"), frame)
        cap.release()
        if not ok or fps <= 0 or width <= 0 or height <= 0:
            raise HTTPException(422, "Video has no decodable reference frame or valid metadata.")
        session.update(status="uploaded", original=dest, filename=Path(file.filename or dest.name).name,
                       metadata={"fps": fps, "frame_count": frames, "width": width, "height": height,
                                 "duration": frames / fps, "file_size_bytes": total})
        return {"session_id": session_id, "filename": session["filename"], **session["metadata"]}
    except Exception:
        from backend.sessions import delete
        delete(session_id)
        raise


@router.get("/sessions/{session_id}/metadata")
async def session_metadata(session_id: str):
    from backend.sessions import get
    s = get(session_id)
    if not s or not s.get("metadata"):
        raise HTTPException(404, "Session not found, expired, or not uploaded.")
    return {"session_id": session_id, "expires_at": s["expires"], "status": s["status"],
            "filename": s["filename"], **s["metadata"]}


@router.get("/sessions/{session_id}/reference-frame")
async def session_reference_frame(session_id: str):
    from backend.sessions import get
    s = get(session_id)
    if not s or not (s["path"] / "reference.jpg").exists():
        raise HTTPException(404, "Reference frame unavailable; session may have expired.")
    return FileResponse(s["path"] / "reference.jpg", media_type="image/jpeg")


def _validate_rois(rois: list[dict]) -> None:
    import cv2
    allowed = {"restricted", "entrance", "exit", "loitering", "crowd", "general"}
    ids = set()
    if not rois:
        raise HTTPException(422, "Define at least one region.")
    for roi in rois:
        points = roi.get("points")
        if not isinstance(points, list) or len(points) < 3:
            raise HTTPException(422, f"ROI {roi.get('name', '')}: a polygon needs at least 3 points.")
        if not roi.get("name") or roi["name"] in ids:
            raise HTTPException(422, "ROI names must be non-empty and unique.")
        ids.add(roi["name"])
        if roi.get("category") not in allowed:
            raise HTTPException(422, f"ROI {roi['name']}: invalid category.")
        try:
            pts = [(float(x), float(y)) for x, y in points]
        except (TypeError, ValueError):
            raise HTTPException(422, f"ROI {roi['name']}: invalid coordinates.")
        if any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in pts):
            raise HTTPException(422, f"ROI {roi['name']}: normalized coordinates must be between 0 and 1.")
        poly = [(round(x * 100000), round(y * 100000)) for x, y in pts]
        if cv2.contourArea(__import__('numpy').array(poly, dtype='int32')) <= 0:
            raise HTTPException(422, f"ROI {roi['name']}: polygon must have non-zero area.")
        def orientation(a, b, c):
            return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        for i in range(len(poly)):
            a, b = poly[i], poly[(i+1) % len(poly)]
            for j in range(i+1, len(poly)):
                if j in {i, (i+1) % len(poly)} or (j+1) % len(poly) == i:
                    continue
                c, d = poly[j], poly[(j+1) % len(poly)]
                if orientation(a,b,c)*orientation(a,b,d) < 0 and orientation(c,d,a)*orientation(c,d,b) < 0:
                    raise HTTPException(422, f"ROI {roi['name']}: self-intersecting polygons are not supported.")
        if roi.get("category") == "loitering" and not (1 <= float(roi.get("loiter_seconds", 20)) <= 3600):
            raise HTTPException(422, f"ROI {roi['name']}: loiter threshold must be 1–3600 seconds.")
        if roi.get("category") == "crowd" and not (2 <= int(roi.get("crowd_threshold", 5)) <= 1000):
            raise HTTPException(422, f"ROI {roi['name']}: crowd threshold must be 2–1000.")


@router.post("/sessions/{session_id}/roi/validate")
async def validate_session_roi(session_id: str, body: dict):
    from backend.sessions import get
    if not get(session_id):
        raise HTTPException(404, "Session not found or expired.")
    _validate_rois(body.get("rois", []))
    return {"valid": True, "count": len(body["rois"])}


@router.put("/sessions/{session_id}/roi")
async def save_session_roi(session_id: str, body: dict):
    from backend.sessions import get
    s = get(session_id)
    if not s:
        raise HTTPException(404, "Session not found or expired.")
    if s.get("status") not in {"uploaded", "roi_configured"}:
        raise HTTPException(409, "ROI cannot be changed after analysis starts.")
    _validate_rois(body.get("rois", []))
    s["roi"] = body["rois"]
    s["status"] = "roi_configured"
    return {"saved": True, "rois": s["roi"]}


@router.get("/sessions/{session_id}/roi")
async def get_session_roi(session_id: str):
    from backend.sessions import get
    s = get(session_id)
    if not s:
        raise HTTPException(404, "Session not found or expired.")
    return {"rois": s.get("roi")}


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    from backend.sessions import delete, get
    session = get(session_id)
    if not session:
        raise HTTPException(404, "Session not found or already expired.")
    if session.get("status") == "processing":
        from backend.services.analysis_service import cancel_analysis
        cancel_analysis(session_id)
        return {"deleted": False, "cleanup_pending": True, "session_id": session_id,
                "message": "Cancellation requested; backend will delete session resources when processing stops."}
    if not delete(session_id):
        raise HTTPException(503, "Backend could not confirm deletion; cleanup will retry at expiry.")
    return {"deleted": True, "session_id": session_id}


@router.post("/videos/upload", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)):
    raise HTTPException(410, "Persistent video uploads are disabled. Create a temporary session at POST /api/sessions and upload to that session.")


@router.get("/videos", response_model=list[dict[str, Any]])
async def list_available_videos():
    """Permanent video history is disabled; active sessions are addressed by ID."""
    return []


@router.get("/videos/{video_id}/metadata", response_model=VideoMetadataResponse)
async def get_video_metadata(video_id: str):
    import cv2

    from backend.sessions import get
    session = get(video_id)
    if not session or not session.get("metadata"):
        raise HTTPException(status_code=404, detail="Session not found or expired.")
    return {"video_id": video_id, "filename": session["filename"], **session["metadata"]}

    video_path = Path(session["original"])

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise HTTPException(status_code=422, detail="Could not open video file via OpenCV.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()

    if fps <= 0 or width <= 0 or height <= 0:
        raise HTTPException(status_code=422, detail="Invalid video dimensions or framerate.")

    return VideoMetadataResponse(
        video_id=video_id,
        filename=vid_record["filename"],
        fps=fps,
        frame_count=frames,
        width=width,
        height=height,
        duration=(frames / fps) if fps > 0 else 0.0,
        file_size_bytes=vid_record["file_size_bytes"],
    )


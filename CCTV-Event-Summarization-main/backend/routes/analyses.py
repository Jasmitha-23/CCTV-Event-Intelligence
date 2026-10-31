"""Analysis creation, status, results, summary, analytics, and overview endpoints."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Optional, Any
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Query

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend import storage
from backend.schemas import (
    AnalysisConfig,
    AnalysisListItem,
    AnalysisResult,
    AnalysisStatus,
    AnalysisStatusResponse,
    AnalyticsResponse,
    CreateAnalysisRequest,
    DashboardOverviewResponse,
    EventRecord,
    MotionStats,
    SummaryResponse,
)
from backend.services.analysis_service import create_and_run_analysis, get_live_progress

router = APIRouter()


def _job_to_list_item(job: dict[str, Any]) -> AnalysisListItem:
    result = job.get("result") or {}
    live = get_live_progress(job["analysis_id"])
    progress = live.get("progress", job.get("progress", 0.0))
    stage = live.get("stage", job.get("stage", ""))
    return AnalysisListItem(
        analysis_id=job["analysis_id"],
        status=AnalysisStatus(job.get("status", "queued")),
        video_filename=job.get("video_filename", "video.mp4"),
        created_at=job.get("created_at", ""),
        completed_at=job.get("completed_at"),
        total_events=result.get("total_events"),
        persons=result.get("persons"),
        processing_seconds=result.get("processing_seconds"),
        progress=progress,
        stage=stage,
    )


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
async def get_dashboard_overview():
    """Aggregate real stats across all completed analyses for the Command Center dashboard."""
    jobs = storage.list_jobs()
    completed_jobs = [
        j for j in jobs
        if "analysis_id" in j
        and not j.get("analysis_id", "").startswith("__")
        and j.get("status") == "completed"
    ]

    total_events = 0
    total_persons = 0
    restricted_violations = 0
    loitering_incidents = 0
    crowding_incidents = 0
    entries = 0
    exits = 0
    event_distribution: dict[str, int] = defaultdict(int)
    active_alerts: list[dict[str, Any]] = []

    for job in completed_jobs:
        res = job.get("result", {})
        evts = res.get("events", [])
        total_events += len(evts)
        total_persons += res.get("persons", 0)

        for e in evts:
            etype = e.get("event_type", "unknown")
            event_distribution[etype] += 1
            if etype == "restricted_entry":
                restricted_violations += 1
                active_alerts.append({
                    "id": f"alert-{len(active_alerts)+1}",
                    "title": "Restricted Zone Intrusion",
                    "zone": e.get("roi", "Restricted_Area").replace("_", " "),
                    "time": e.get("start_time", "00:00:00"),
                    "severity": "CRITICAL",
                    "object_id": e.get("object_id"),
                    "confidence": e.get("confidence", 0.0),
                })
            elif etype == "loitering":
                loitering_incidents += 1
                active_alerts.append({
                    "id": f"alert-{len(active_alerts)+1}",
                    "title": "Loitering Alert",
                    "zone": e.get("roi", "Main_Area").replace("_", " "),
                    "time": e.get("start_time", "00:00:00"),
                    "severity": "WARNING",
                    "object_id": e.get("object_id"),
                    "confidence": e.get("confidence", 0.0),
                })
            elif etype == "crowding":
                crowding_incidents += 1
                active_alerts.append({
                    "id": f"alert-{len(active_alerts)+1}",
                    "title": "High Occupancy / Crowding",
                    "zone": e.get("roi", "Main_Area").replace("_", " "),
                    "time": e.get("start_time", "00:00:00"),
                    "severity": "WARNING",
                    "count": e.get("maximum_people", 5),
                })
            elif etype == "entry":
                entries += 1
            elif etype == "exit":
                exits += 1

    # Keep top 10 most recent alerts
    active_alerts = active_alerts[-10:]
    active_alerts.reverse()

    all_analysis_items = [
        _job_to_list_item(j) for j in jobs
        if "analysis_id" in j and not j.get("analysis_id", "").startswith("__")
    ]
    all_analysis_items.sort(key=lambda x: x.created_at, reverse=True)

    # No occupancy percentage is reported without a configured capacity denominator.
    occupancy_rate = 0.0

    return DashboardOverviewResponse(
        total_videos=len(all_analysis_items),
        total_events=total_events,
        persons_detected=total_persons,
        restricted_violations=restricted_violations,
        loitering_incidents=loitering_incidents,
        crowding_incidents=crowding_incidents,
        average_occupancy_rate=occupancy_rate,
        system_status="ONLINE",
        active_alerts=active_alerts,
        recent_sessions=all_analysis_items[:6],
        event_distribution=dict(event_distribution),
    )


@router.post("/analyses", response_model=AnalysisStatusResponse, status_code=202)
async def create_analysis(body: CreateAnalysisRequest):
    from backend.sessions import get
    session = get(body.video_id)
    if not session or not session.get("metadata"):
        raise HTTPException(status_code=404, detail="Session not found or expired. Upload the video again.")
    if not session.get("roi"):
        raise HTTPException(status_code=409, detail="Configure and save this video's ROI before analysis.")
    if session.get("status") != "roi_configured":
        raise HTTPException(status_code=409, detail="Analysis has already started for this session.")
    vid_record = {"video_id": body.video_id, "filename": session["filename"], "path": str(session["original"])}

    video_path = Path(vid_record["path"])
    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"Source video file not found at {video_path}")

    config_dict = body.config.model_dump()
    session["status"] = "processing"

    analysis_id = await create_and_run_analysis(
        video_path=str(video_path),
        output_dir_base=str(session["path"]),
        config=config_dict,
        video_id=body.video_id,
        video_filename=vid_record["filename"],
        roi_config=session["roi"],
        session_id=body.video_id,
    )

    job = storage.get_job(analysis_id)
    return AnalysisStatusResponse(
        analysis_id=analysis_id,
        status=AnalysisStatus.QUEUED,
        progress=0.0,
        stage="Queued for processing",
        created_at=job.get("created_at", ""),
    )


@router.get("/analyses", response_model=list[AnalysisListItem])
async def list_analyses():
    jobs = storage.list_jobs()
    analysis_jobs = [
        j for j in jobs
        if "analysis_id" in j and not j.get("analysis_id", "").startswith("__")
    ]
    analysis_jobs.sort(key=lambda j: j.get("created_at", ""), reverse=True)
    return [_job_to_list_item(j) for j in analysis_jobs]


@router.get("/analyses/{analysis_id}/status", response_model=AnalysisStatusResponse)
async def get_analysis_status(analysis_id: str):
    from backend.sessions import get
    if not get(analysis_id): raise HTTPException(404, "Session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")

    live = get_live_progress(analysis_id)
    progress = live.get("progress", job.get("progress", 0.0))
    stage = live.get("stage", job.get("stage", ""))

    return AnalysisStatusResponse(
        analysis_id=analysis_id,
        status=AnalysisStatus(job.get("status", "queued")),
        progress=progress,
        stage=stage,
        error=job.get("error"),
        created_at=job.get("created_at", ""),
        completed_at=job.get("completed_at"),
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisResult)
async def get_analysis(analysis_id: str):
    from backend.sessions import get
    if not get(analysis_id): raise HTTPException(404, "Session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")

    result = job.get("result") or {}
    ms = result.get("motion_stats") or {}

    return AnalysisResult(
        analysis_id=analysis_id,
        status=AnalysisStatus(job.get("status", "queued")),
        video_id=job.get("video_id", ""),
        config=AnalysisConfig(**job.get("config", {})),
        created_at=job.get("created_at", ""),
        completed_at=job.get("completed_at"),
        processing_seconds=result.get("processing_seconds"),
        metadata=result.get("metadata"),
        persons=result.get("persons"),
        maximum_crowd=result.get("maximum_crowd"),
        total_events=result.get("total_events"),
        motion_stats=MotionStats(**ms) if ms else None,
        vector_search_ready=result.get("vector_search_ready", False),
        error=job.get("error"),
    )


@router.get("/analyses/{analysis_id}/events", response_model=list[EventRecord])
async def get_events(
    analysis_id: str,
    event_type: Optional[str] = Query(None),
    roi: Optional[str] = Query(None),
):
    from backend.sessions import get
    if not get(analysis_id): raise HTTPException(404, "Session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")

    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail=f"Analysis is currently '{job.get('status')}'.")

    events = job.get("result", {}).get("events", [])

    if event_type:
        events = [e for e in events if e.get("event_type") == event_type]
    if roi:
        events = [e for e in events if e.get("roi") == roi]

    return [EventRecord(**e) for e in events]


@router.get("/analyses/{analysis_id}/summary", response_model=SummaryResponse)
async def get_summary(analysis_id: str):
    from summarizer import build_summary

    from backend.sessions import get
    if not get(analysis_id): raise HTTPException(404, "Session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail=f"Analysis is currently '{job.get('status')}'.")

    events = job.get("result", {}).get("events", [])
    summary_text = build_summary(events)

    breakdown: dict[str, int] = defaultdict(int)
    for e in events:
        t = e.get("event_type", "unknown")
        breakdown[t] += 1

    return SummaryResponse(
        analysis_id=analysis_id,
        summary_text=summary_text,
        total_events=len(events),
        event_breakdown=dict(breakdown),
    )


@router.get("/analyses/{analysis_id}/analytics", response_model=AnalyticsResponse)
async def get_analytics(analysis_id: str):
    from backend.sessions import get
    if not get(analysis_id): raise HTTPException(404, "Session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail=f"Analysis is currently '{job.get('status')}'.")

    result = job.get("result", {})
    events = result.get("events", [])
    ms = result.get("motion_stats", {})

    type_dist: dict[str, int] = defaultdict(int)
    roi_dist: dict[str, int] = defaultdict(int)
    time_buckets: dict[str, int] = defaultdict(int)

    for e in events:
        t = e.get("event_type", "unknown")
        type_dist[t] += 1
        r = e.get("roi", "Global")
        if r:
            roi_dist[r] += 1

        ts = e.get("start_time", "00:00:00")
        parts = ts.split(":")
        if len(parts) >= 2:
            time_buckets[f"{parts[0]}:{parts[1]}"] += 1

    events_over_time = [{"time": k, "count": v} for k, v in sorted(time_buckets.items())]

    return AnalyticsResponse(
        analysis_id=analysis_id,
        total_events=len(events),
        event_type_distribution=dict(type_dist),
        events_over_time=events_over_time,
        roi_distribution=dict(roi_dist),
        persons_tracked=result.get("persons", 0),
        maximum_crowd=result.get("maximum_crowd", 0),
        motion_efficiency=ms.get("saved_ratio", 0.0),
        processing_seconds=result.get("processing_seconds", 0.0),
    )


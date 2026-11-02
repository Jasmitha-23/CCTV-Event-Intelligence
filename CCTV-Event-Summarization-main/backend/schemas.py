"""Pydantic schemas for SENTINEL FastAPI backend."""
from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class AnalysisStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MotionMethod(str, Enum):
    BG_SUB = "bg_sub"
    FRAME_DIFF = "frame_diff"


class AnalysisConfig(BaseModel):
    confidence: float = Field(0.35, ge=0.1, le=0.9, description="Minimum YOLO confidence threshold")
    loiter_seconds: float = Field(20.0, ge=5.0, le=120.0, description="Loiter duration trigger in seconds")
    crowd_threshold: int = Field(5, ge=2, le=30, description="Number of people triggering crowd event")
    frame_sample: int = Field(1, ge=1, le=10, description="Process every Nth frame")
    motion_threshold: float = Field(0.01, ge=0.0, le=0.05, description="MOG2 motion ratio threshold")
    motion_method: MotionMethod = MotionMethod.BG_SUB


class CreateAnalysisRequest(BaseModel):
    video_id: str
    config: AnalysisConfig = Field(default_factory=AnalysisConfig)


class AnalysisStatusResponse(BaseModel):
    analysis_id: str
    status: AnalysisStatus
    progress: float = Field(0.0, ge=0.0, le=1.0)
    stage: str = ""
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class VideoMetadataResponse(BaseModel):
    video_id: str
    filename: str
    fps: float
    frame_count: int
    width: int
    height: int
    duration: float
    file_size_bytes: int


class EventRecord(BaseModel):
    event_id: str
    event_type: str
    start_time: str
    end_time: str
    object_id: Optional[int] = None
    object_class: str = "person"
    roi: str = ""
    duration_seconds: float = 0.0
    confidence: float = 0.0
    maximum_people: Optional[int] = None


class MotionStats(BaseModel):
    evaluated: int = 0
    passed: int = 0
    bypassed: int = 0
    saved_ratio: float = 0.0


class AnalysisResult(BaseModel):
    analysis_id: str
    status: AnalysisStatus
    video_id: str
    config: AnalysisConfig
    created_at: str
    completed_at: Optional[str] = None
    processing_seconds: Optional[float] = None
    metadata: Optional[dict[str, Any]] = None
    persons: Optional[int] = None
    maximum_crowd: Optional[int] = None
    total_events: Optional[int] = None
    motion_stats: Optional[MotionStats] = None
    vector_search_ready: bool = False
    error: Optional[str] = None


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(6, ge=1, le=20)
    similarity_threshold: float = Field(0.22, ge=0.05, le=0.50)


class KeyframeResult(BaseModel):
    analysis_id: str
    keyframe_id: int
    frame_index: int
    timestamp: float
    start_time: str
    image_url: str
    score: float
    labels: list[str] = Field(default_factory=list)
    active_rois: list[str] = Field(default_factory=list)
    track_ids: list[int] = Field(default_factory=list)
    related_event_ids: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    status: str  # "match" | "no_match" | "error"
    results: list[KeyframeResult] = Field(default_factory=list)
    message: str = ""
    query_analysis: dict[str, Any] = Field(default_factory=dict)
    search_method: str = ""
    total_results: int = 0


class SummaryResponse(BaseModel):
    analysis_id: str
    summary_text: str
    total_events: int
    event_breakdown: dict[str, int] = Field(default_factory=dict)


class AnalyticsResponse(BaseModel):
    analysis_id: str
    total_events: int
    event_type_distribution: dict[str, int]
    events_over_time: list[dict[str, Any]]
    roi_distribution: dict[str, int]
    persons_tracked: int
    maximum_crowd: int
    motion_efficiency: float
    processing_seconds: float


class HealthResponse(BaseModel):
    status: str
    version: str
    python_ok: bool
    yolo_available: bool
    clip_available: bool
    faiss_available: bool
    data_dir: str
    output_dir: str


class UploadResponse(BaseModel):
    video_id: str
    filename: str
    file_size_bytes: int
    message: str


class AnalysisListItem(BaseModel):
    analysis_id: str
    status: AnalysisStatus
    video_filename: str
    created_at: str
    completed_at: Optional[str] = None
    total_events: Optional[int] = None
    persons: Optional[int] = None
    processing_seconds: Optional[float] = None
    progress: float = 0.0
    stage: str = ""


class DashboardOverviewResponse(BaseModel):
    total_videos: int
    total_events: int
    persons_detected: int
    restricted_violations: int
    loitering_incidents: int
    crowding_incidents: int
    average_occupancy_rate: float
    system_status: str
    active_alerts: list[dict[str, Any]] = Field(default_factory=list)
    recent_sessions: list[AnalysisListItem] = Field(default_factory=list)
    event_distribution: dict[str, int] = Field(default_factory=dict)


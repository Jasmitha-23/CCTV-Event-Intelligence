"""Semantic video search endpoint using CLIP + FAISS + YOLO metadata."""
from __future__ import annotations
import sys
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend import storage
from backend.schemas import KeyframeResult, SearchRequest, SearchResponse

router = APIRouter()
_search_executor = ThreadPoolExecutor(max_workers=2)


@router.post("/analyses/{analysis_id}/search", response_model=SearchResponse)
async def semantic_search(analysis_id: str, body: SearchRequest):
    """Execute hybrid semantic + metadata keyframe search over analyzed footage."""
    from backend.sessions import get
    if not get(analysis_id):
        raise HTTPException(status_code=404, detail="Analysis session not found or expired.")
    job = storage.get_job(analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    if job.get("status") != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Analysis is currently '{job.get('status')}'. Must be completed before search."
        )

    result = job.get("result", {})
    output_dir = Path(job.get("output_dir", ""))
    faiss_p = result.get("faiss_index")
    meta_p = result.get("keyframes_meta")

    if not faiss_p or not Path(faiss_p).exists():
        # Check standard location in output_dir
        candidate_faiss = output_dir / "keyframes.faiss"
        candidate_npy = output_dir / "keyframes_embeddings.npy"
        if candidate_faiss.exists():
            faiss_p = str(candidate_faiss)
        elif candidate_npy.exists():
            faiss_p = str(candidate_npy)

    if not meta_p or not Path(meta_p).exists():
        candidate_meta = output_dir / "keyframes_meta.json"
        if candidate_meta.exists():
            meta_p = str(candidate_meta)

    # If no index exists, we can still fall back to event/metadata matching or live re-encode
    if not faiss_p and not meta_p:
        raise HTTPException(
            status_code=422,
            detail="No keyframe index or metadata found for this analysis run."
        )

    def _do_search():
        from summarizer import search_keyframes
        return search_keyframes(
            query=body.query,
            index_source=faiss_p,
            meta_source=meta_p or result.get("keyframes", []),
            top_k=body.top_k,
            similarity_threshold=body.similarity_threshold,
            events=result.get("events", []),
        )

    loop = asyncio.get_event_loop()
    search_res = await loop.run_in_executor(_search_executor, _do_search)

    # Build response keyframe objects with browser-accessible image URLs
    kf_results: list[KeyframeResult] = []
    for kf in search_res.get("results", []):
        img_path = kf.get("image_path", "")
        img_filename = Path(img_path).name if img_path else ""
        image_url = f"/api/analyses/{analysis_id}/keyframes/{img_filename}" if img_filename else ""

        kf_results.append(KeyframeResult(
            keyframe_id=kf.get("keyframe_id", 0),
            frame_index=kf.get("frame_index", 0),
            timestamp=kf.get("timestamp", 0.0),
            start_time=kf.get("start_time", "00:00:00"),
            image_url=image_url,
            score=round(float(kf.get("score", 0.0)), 4),
            labels=kf.get("labels", []),
            active_rois=kf.get("active_rois", []),
        ))

    return SearchResponse(
        status=search_res.get("status", "no_match"),
        results=kf_results,
        message=search_res.get("message", ""),
        query_analysis=search_res.get("query_analysis", {}),
        search_method=search_res.get("search_method", ""),
        total_results=len(kf_results),
    )


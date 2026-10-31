"""Health check and engine status endpoint."""
from __future__ import annotations
import sys
from pathlib import Path
from fastapi import APIRouter

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    yolo_ok = False
    try:
        import ultralytics  # noqa: F401
        yolo_ok = True
    except ImportError:
        pass

    clip_ok = False
    try:
        import sentence_transformers  # noqa: F401
        clip_ok = True
    except ImportError:
        pass

    faiss_ok = False
    try:
        import faiss  # noqa: F401
        faiss_ok = True
    except ImportError:
        pass

    return HealthResponse(
        status="ok",
        version="2.0.0",
        python_ok=True,
        yolo_available=yolo_ok,
        clip_available=clip_ok,
        faiss_available=faiss_ok,
        data_dir="disabled: session-scoped temporary storage only",
        output_dir="disabled: session-scoped temporary storage only",
    )


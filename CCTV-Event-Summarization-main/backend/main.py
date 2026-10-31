"""SENTINEL FastAPI backend application entry point."""
from __future__ import annotations

import sys
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.routes import analyses, exports, health, search, videos

app = FastAPI(
    title="SENTINEL Intelligence API",
    description="CCTV Event Summarization & Temporal Intelligence Engine",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

PREFIX = "/api"
app.include_router(health.router, prefix=PREFIX, tags=["Health"])
app.include_router(videos.router, prefix=PREFIX, tags=["Videos"])
app.include_router(analyses.router, prefix=PREFIX, tags=["Analyses"])
app.include_router(search.router, prefix=PREFIX, tags=["Search"])
app.include_router(exports.router, prefix=PREFIX, tags=["Exports"])


@app.get("/")
async def root():
    return {
        "platform": "SENTINEL — CCTV Security & Event Intelligence",
        "version": "2.0.0",
        "status": "operational",
        "documentation": "/api/docs",
    }


@app.on_event("startup")
async def on_startup():
    from backend.sessions import cleanup_expired, cleanup_stale_directories
    cleanup_expired()
    cleanup_stale_directories()
    print("[SENTINEL] API v2.0 initialized.")


@app.on_event("shutdown")
async def on_shutdown():
    from backend.sessions import cleanup_all
    cleanup_all()

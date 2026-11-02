# SENTINEL

SENTINEL analyzes CCTV footage in temporary sessions. The workflow is **upload → configure per-video regions → analyze → review events/search → end session**. The React application is the supported video workflow; the legacy Streamlit uploader is disabled.

## Privacy and session lifecycle

The FastAPI backend creates one isolated directory per opaque session ID under the operating system temporary directory, or `SENTINEL_TEMP_DIR` when configured. Original video, preview frame, annotated video, event exports, keyframes, embeddings and vector index are written only under that directory. Job/session metadata is held in process memory and is not written to the old `sentinel_jobs.json`. The backend removes resources on an explicit session deletion, failed upload/analysis, TTL expiry (periodic janitor), and normal shutdown. Sessions expire after `SENTINEL_SESSION_TTL` seconds (default 3600). A crash can leave files behind until a later startup stale-directory sweep; cleanup is best effort. Filesystem deletion does not guarantee secure erasure from SSD wear-leveling, OS caches, backups, swap, or forensic recovery. Use an encrypted, access-controlled temp volume and short TTL for sensitive deployments.

Session IDs are bearer capabilities: anyone who obtains one can access that active session. Do not expose them in public logs or share them. Run behind HTTPS and add deployment authentication/rate limiting before exposing the API beyond localhost. The included CORS configuration is development-oriented.

## Dynamic ROI and event support

The backend extracts the first decodable frame. The frontend editor draws normalized polygon coordinates in the 0..1 range on that frame; the backend validates unique names, categories, point count, coordinate bounds, and non-zero area, then scales coordinates to each decoded processing frame. A new upload always creates a new session with no ROI configuration. ROI is immutable after analysis starts.

Supported rules use tracked object foot points and track membership transitions: restricted-zone entry, entrance-zone entry, exit-zone arrival, generic entry/leave, loitering for loitering ROIs, and crowd threshold events for crowd ROIs. Detection is limited to the configured person/vehicle detector classes and tracker quality. The system does not infer authorization or identity. The editor supports polygon and rectangle drawing, region redraw, 1% translation controls, scaling about the center, colors, names, categories, thresholds, enabled state, and deletion. Individual vertex dragging is not implemented.

The analysis writes annotated frames to a temporary MP4, then requires FFmpeg (`imageio-ffmpeg`) to encode a browser-compatible H.264/yuv420p MP4 with fast-start metadata. Encoding or output validation failures mark analysis as failed and delete its temporary media while preserving the error status until session expiry. The annotated and original video endpoints support single HTTP byte ranges for browser seeking. Semantic keyframe results include their exact session ID and timestamp; selecting a result opens that session's annotated player and seeks after video metadata loads.

The dashboard has no demonstration feeds or generated statistics. It lists only sessions and event data held by the current backend process. Refreshing the frontend does not restore a selected analysis; restarting the backend invalidates all sessions and their temporary media.

## Setup (Windows PowerShell)

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window:

```powershell
cd .\frontend
npm ci
npm run dev
```

Open `http://localhost:5173`; API docs are at `http://127.0.0.1:8000/api/docs`.

Set `SENTINEL_TEMP_DIR` to a private temporary volume and `SENTINEL_SESSION_TTL` to the retention window in seconds in the PowerShell process environment before starting uvicorn (the `.env.example` is a template; this backend does not auto-load `.env`). For example, `$env:SENTINEL_TEMP_DIR = Join-Path $env:TEMP 'sentinel-private'` and `$env:SENTINEL_SESSION_TTL = '1800'`. The Vite development proxy uses `/api` by default, so no frontend `.env` file is needed for local setup. The YOLO weights file and CCTV footage are excluded from the repository; Ultralytics downloads `yolo11n.pt` automatically on the first analysis if it is not already cached, which requires internet access. CLIP/FAISS indexing can be resource-intensive.

## Session API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/sessions` | Create an ephemeral session |
| POST | `/api/sessions/{id}/upload` | Upload and validate a video |
| GET | `/api/sessions/{id}/metadata` | Session metadata and expiry |
| GET | `/api/sessions/{id}/reference-frame` | Temporary ROI background frame |
| POST | `/api/sessions/{id}/roi/validate` | Validate proposed ROIs |
| PUT/GET | `/api/sessions/{id}/roi` | Save/read this video's ROI configuration |
| POST | `/api/analyses` | Start analysis; `video_id` is the session ID |
| GET | `/api/analyses/{id}/status` | Processing status |
| GET | `/api/analyses/{id}/events` | Session events |
| POST | `/api/analyses/{id}/search` | Session-scoped semantic search |
| GET | `/api/sessions/{id}/video/original` | Range-capable original video stream |
| GET | `/api/analyses/{id}/video` | Range-capable annotated video stream |
| DELETE | `/api/sessions/{id}` | End session; during processing reports cleanup pending |

Legacy `/api/videos/upload` now returns `410 Gone`; permanent upload/history is disabled. The existing analysis export routes remain session-lifetime-only.

## Checks

```powershell
python -m unittest tests.test_search -v
python -m compileall -q backend video_processor.py event_engine.py detector.py
cd .\frontend; npm run build
```

Automated checks do not establish real-footage detection accuracy. This checkout did not include a designated validation set, so performance, cross-camera ROI event correctness, CPU/GPU behavior, CLIP relevance calibration, and full playback/cleanup acceptance scenarios still require representative local CCTV clips and manual verification.

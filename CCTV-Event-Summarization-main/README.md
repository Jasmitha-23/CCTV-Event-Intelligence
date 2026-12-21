# SENTINEL – CCTV Event Intelligence

An AI-powered CCTV video analytics platform that transforms raw surveillance footage into meaningful events, searchable insights, and visual summaries.

SENTINEL helps users analyze CCTV footage, identify important activities, configure monitoring zones, and review detected events through an interactive dashboard.

## Overview

Traditional CCTV systems generate large amounts of video footage that require continuous manual monitoring. Finding specific incidents and understanding what happened can be time-consuming.

SENTINEL addresses this problem by combining computer vision, object detection, tracking, and event analysis to extract meaningful information from uploaded CCTV footage.

Users can upload a video, configure regions of interest, analyze activities, and review detected events through a web-based interface.

## Key Features

### 1. Intelligent Object Detection
- Detects configured person and vehicle classes in CCTV footage.
- Uses YOLO-based object detection.
- Tracks detected objects across video frames.

### 2. Dynamic Region of Interest (ROI)
- Draw custom monitoring zones directly on video frames.
- Configure polygon and rectangular regions.
- Assign names, categories, and event thresholds.
- Enable, disable, resize, translate, and delete monitoring regions.

### 3. Automated Event Detection
Supports configurable event rules, including:
- Restricted-zone entry.
- Entrance-zone entry.
- Exit-zone arrival.
- Generic entry and leave events.
- Loitering detection.
- Crowd threshold events.

### 4. Event Summarization and Search
- Extracts meaningful information from analyzed footage.
- Supports semantic search over relevant video keyframes.
- Helps users locate events without manually reviewing the entire video.
- Provides event timestamps and associated session information.

### 5. Interactive Dashboard
- Upload and analyze CCTV videos.
- Configure monitoring regions.
- Review detected events.
- Search for relevant activities.
- View original and annotated video playback.

### 6. Privacy-Focused Session Management
- Uses isolated temporary sessions for video processing.
- Stores uploaded and generated media within session-specific directories.
- Supports automatic cleanup of expired sessions.
- Avoids retaining uploaded footage as permanent application data by default.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Object Detection | YOLO |
| Computer Vision | OpenCV |
| Object Tracking | Custom tracking pipeline |
| Semantic Search | Sentence Transformers, FAISS |
| Video Processing | FFmpeg |
| Data Visualization | Recharts |
| API Communication | Axios |

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[React + TypeScript Frontend]
    B --> C[FastAPI Backend]
    C --> D[Video Processing Pipeline]
    D --> E[YOLO Object Detection]
    E --> F[Object Tracking]
    F --> G[Event Detection Engine]
    G --> H[Event Summarization]
    H --> I[Keyframe Embeddings]
    I --> J[FAISS Semantic Search]
    J --> K[Dashboard Results]
    K --> B
```

## Application Workflow

1. **Upload Video:** The user uploads CCTV footage through the dashboard.
2. **Configure Monitoring Zones:** The user draws and configures regions of interest.
3. **Analyze Footage:** The backend processes video frames using the computer vision pipeline.
4. **Detect Activities:** Objects are detected and tracked, and configured event rules are evaluated.
5. **Generate Results:** Relevant events, annotated footage, and searchable keyframes are generated.
6. **Review and Search:** Users explore detected events and search for relevant activities through the dashboard.

## Project Structure

```text
CCTV-Event-Intelligence/
│
├── backend/
│   ├── routes/
│   ├── services/
│   ├── main.py
│   ├── schemas.py
│   ├── sessions.py
│   └── storage.py
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
│
├── data/
├── outputs/
├── tests/
│
├── detector.py
├── event_engine.py
├── summarizer.py
├── tracker.py
├── video_processor.py
├── config.py
├── utils.py
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Jasmitha-23/CCTV-Event-Intelligence.git

cd CCTV-Event-Intelligence
```

### 2. Set Up the Python Backend

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the FastAPI server:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The backend will run at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/api/docs`

### 3. Set Up the Frontend

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm ci
```

Start the development server:

```bash
npm run dev
```

Open the application at:

`http://localhost:5173`

## Configuration

The project includes an `.env.example` file containing example configuration options.

Important settings include:

- `SENTINEL_TEMP_DIR` – Configures the temporary storage location.
- `SENTINEL_SESSION_TTL` – Controls the session time-to-live.

The backend does not automatically load `.env`; configure environment variables in your shell before starting the backend.

YOLO model weights are not included in the repository. The required `yolo11n.pt` model is downloaded by Ultralytics when needed.

## Testing and Validation

Backend tests:

```bash
python -m unittest tests.test_search -v
```

Python compilation check:

```bash
python -m compileall -q backend video_processor.py event_engine.py detector.py
```

Frontend production build:

```bash
cd frontend
npm run build
```

## Privacy and Security

- Uploaded videos are processed within isolated temporary sessions.
- Session media is removed during session cleanup, failed processing, and expiration handling.
- Session identifiers act as bearer capabilities and should not be shared publicly.
- The application should be deployed with appropriate authentication, HTTPS, and access controls before public exposure.
- Filesystem deletion does not guarantee secure erasure.

## Limitations

- Detection performance depends on video quality, lighting, camera angle, and object visibility.
- Event detection depends on correctly configured monitoring regions and thresholds.
- Automated checks do not establish real-world detection accuracy.
- Representative CCTV footage and manual validation are needed to evaluate performance.
- Semantic search and video processing can require significant computational resources.

## Future Improvements

- Improved detection and tracking under crowded and low-light conditions.
- More advanced event classification and summarization.
- Real-time CCTV stream integration.
- Improved search and filtering capabilities.
- Performance optimization for large video files.

## Author

**Jasmitha Reddy**

GitHub: [@Jasmitha-23](https://github.com/Jasmitha-23)

---

*Built to make CCTV footage more searchable, understandable, and actionable through intelligent video analytics.*

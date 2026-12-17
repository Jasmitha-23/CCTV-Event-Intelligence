# CCTV-Event-Intelligence
An intelligent CCTV event summarization system that detects activities, processes video events, and generates meaningful natural-language summaries from surveillance footage.

# SENTINEL – Intelligent CCTV Event Summarization

An intelligent video surveillance and event summarization system that transforms raw CCTV footage into structured, searchable, and meaningful event information.

---

## 1. Overview

**SENTINEL** is an intelligent CCTV video analysis platform designed to automate the monitoring and analysis of surveillance footage.

Traditional CCTV systems require security personnel to continuously monitor video feeds or manually review hours of recorded footage to identify important incidents. This process is time-consuming, inefficient, and difficult to scale.

SENTINEL addresses this problem by combining computer vision, object detection, object tracking, temporal event analysis, and semantic video retrieval.

The system processes uploaded CCTV footage, identifies relevant objects, tracks their movements, detects events within user-defined regions, and generates structured event information that can be reviewed through a web-based dashboard.

The platform also supports semantic keyframe retrieval, allowing users to search for relevant video moments using text-based descriptions.

## 2. Problem Statement

Conventional CCTV surveillance systems primarily focus on recording video rather than understanding the activities taking place within it.

Some of the major challenges include:

- **Manual Monitoring:** Continuous monitoring requires significant human effort.
- **Time-Consuming Investigation:** Finding a particular incident in hours of footage is difficult.
- **Limited Context:** Individual detections do not necessarily explain the sequence of activities.
- **Incident Identification:** Important events may be overlooked during manual surveillance.
- **Information Retrieval:** Searching for a particular activity within recorded footage is inefficient.

SENTINEL aims to address these challenges through automated video analysis and temporal event summarization.

## 3. Key Features

### 3.1 Object Detection

- Uses YOLO11 for detecting relevant objects in CCTV footage.
- Supports person and selected vehicle classes.
- Uses confidence thresholds to control detection sensitivity.

### 3.2 Object Tracking

- Integrates ByteTrack for maintaining object identities across video frames.
- Tracks detected objects to understand their movement over time.
- Provides tracking information for subsequent event analysis.

### 3.3 Dynamic Region of Interest (ROI)

- Allows users to define custom regions directly on a video frame.
- Supports polygon-based region creation.
- Allows regions to be named and categorized.
- Supports region types such as restricted areas, entrances, exits, and crowd-monitoring zones.
- Provides configurable thresholds and enable/disable controls.

### 3.4 Temporal Event Detection

SENTINEL analyses object movements and region transitions to identify events such as:

- Restricted-zone entry.
- Entrance-zone entry.
- Exit-zone arrival.
- General region entry and exit.
- Loitering within configured regions.
- Crowd threshold events.

Events are generated using tracking information, region membership, and temporal conditions.

### 3.5 Video Summarization

- Processes video footage to identify relevant moments.
- Organizes detected events into structured information.
- Provides event timestamps and associated object and region information.
- Supports annotated video output.

### 3.6 Semantic Keyframe Search

- Supports text-based retrieval of relevant video moments.
- Uses CLIP-based embeddings for semantic similarity.
- Uses FAISS for efficient vector similarity search.
- Helps users locate relevant keyframes without manually reviewing the entire video.

### 3.7 Event Dashboard

- Provides a web-based interface for video analysis.
- Displays detected events and their associated timestamps.
- Supports event search and review.
- Provides access to annotated video and analysis exports.

### 3.8 Session-Based Video Processing

- Creates an isolated session for each uploaded video.
- Stores temporary processing data separately for each session.
- Removes session data when the session is deleted or expires.
- Avoids maintaining permanent video-upload history.

---

## 4. System Architecture

SENTINEL follows a frontend-backend architecture.

```text
             USER
               |
               v
       REACT FRONTEND
               |
               | HTTP Requests
               v
        FASTAPI BACKEND
               |
               v
       VIDEO PROCESSING
               |
       +-------+--------+
       |                |
       v                v
  YOLO11 Detection   ByteTrack
       |                |
       +-------+--------+
               |
               v
       TEMPORAL EVENT ENGINE
               |
               v
       EVENT GENERATION
               |
       +-------+--------+
       |                |
       v                v
  Video Annotation  Keyframe Extraction
                        |
                        v
                 CLIP Embeddings
                        |
                        v
                   FAISS Index
                        |
                        v
               SEMANTIC SEARCH
                        |
                        v
               REACT DASHBOARD
```

### Architecture Components

| Component | Responsibility |
|---|---|
| React Frontend | User interface for uploading videos, configuring ROIs, and reviewing results. |
| FastAPI Backend | Handles API requests, sessions, uploads, and analysis operations. |
| YOLO11 | Detects people and selected vehicle classes. |
| ByteTrack | Tracks detected objects across video frames. |
| Event Engine | Identifies temporal events using tracking and ROI information. |
| CLIP | Generates semantic embeddings for keyframe retrieval. |
| FAISS | Performs similarity-based vector search. |
| OpenCV | Supports video processing and frame operations. |
| FFmpeg | Encodes annotated video output. |

---

## 5. Technology Stack

### Frontend
- React
- JavaScript
- HTML
- CSS
- Vite

### Backend
- Python
- FastAPI
- Uvicorn

### Computer Vision
- YOLO11
- OpenCV
- ByteTrack
- NumPy

### Semantic Search
- CLIP
- Sentence Transformers
- FAISS

### Video Processing
- FFmpeg
- ImageIO-FFmpeg

### Version Control
- Git
- GitHub

---

## 6. Project Structure

The repository is organized into frontend, backend, data storage, testing, and video-processing components.

```text
CCTV-Event-Summarization/
│
├── backend/                     # FastAPI backend application
│
├── data/                        # Input data and temporary data
│
├── frontend/                    # React frontend application
│
├── outputs/                     # Generated processing outputs
│
├── tests/                       # Test cases
│
├── app.py                       # Legacy Streamlit dashboard
├── config.py                    # Configuration and default parameters
├── detector.py                  # Object detection and motion filtering
├── event_engine.py              # Temporal event detection and processing
├── summarizer.py                # Video summarization functionality
├── tracker.py                   # Object tracking
├── utils.py                     # Utility functions
├── video_processor.py           # Video processing pipeline
│
├── requirements.txt             # Python dependencies
├── .env.example                 # Example environment variables
├── .gitignore                   # Git exclusion rules
├── README.md                    # Project documentation
└── LICENSE                      # Project license
```

---

## 7. Installation and Setup

Follow the steps below to run SENTINEL locally.

### Prerequisites

Install the following before starting:

- Python 3.10 or a compatible version supported by the dependencies.
- Node.js and npm.
- Git.
- FFmpeg support through the `imageio-ffmpeg` dependency.
- Internet connection for downloading model weights when required.

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/CCTV-Event-Summarization.git
```

Navigate into the project directory:

```bash
cd CCTV-Event-Summarization
```

### Step 2: Create a Python Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If you are using Command Prompt:

```cmd
.\.venv\Scripts\activate.bat
```

### Step 3: Install Python Dependencies

```bash
python -m pip install --upgrade pip
```

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

The repository contains an `.env.example` file.

For a local PowerShell session, temporary storage can be configured using:

```powershell
$env:SENTINEL_TEMP_DIR = Join-Path $env:TEMP 'sentinel-private'
$env:SENTINEL_SESSION_TTL = '3600'
```

- `SENTINEL_TEMP_DIR`: Directory used for temporary session data.
- `SENTINEL_SESSION_TTL`: Session lifetime in seconds. The default is 3600 seconds.

**Important:** The backend does not automatically load `.env`. Set environment variables in your terminal or configure an appropriate environment-loading mechanism if you choose to use a `.env` file.

### Step 5: Install Frontend Dependencies

Open a second terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm ci
```

---

## 8. Running the Application

SENTINEL uses separate frontend and backend development servers.

### Terminal 1: Start the Backend

From the project root, activate the Python virtual environment and run:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

FastAPI interactive API documentation:

```text
http://127.0.0.1:8000/api/docs
```

### Terminal 2: Start the Frontend

Navigate to the frontend directory:

```bash
cd frontend
```

Start the development server:

```bash
npm run dev
```

Open the application in your browser:

```text
http://localhost:5173
```

**Note:** Keep both terminals running while using the application.

---

## 9. Application Workflow

The application follows a session-based video analysis workflow.

### Step 1: Upload Video

The user uploads a CCTV video through the React interface.

The backend creates an isolated session and stores the uploaded video in its temporary session directory.

### Step 2: Configure Regions of Interest

The application displays a reference frame from the uploaded video.

The user can draw and configure regions such as:

- Restricted areas.
- Entrance areas.
- Exit areas.
- Crowd-monitoring areas.

Region coordinates are represented in normalized values and validated by the backend.

### Step 3: Start Analysis

The backend processes the uploaded video using the configured detection and tracking pipeline.

### Step 4: Object Detection and Tracking

YOLO11 detects relevant objects, while ByteTrack maintains object tracks across frames.

### Step 5: Event Detection

The temporal event engine evaluates object movement and region transitions to identify relevant activities.

### Step 6: Video Annotation and Keyframe Processing

The system generates annotated video output and extracts relevant keyframes for semantic retrieval.

### Step 7: Review and Search

Users can review detected events, search for relevant keyframes, and access available analysis outputs through the dashboard.

### Step 8: End Session

When the session is deleted or expires, its temporary files are removed on a best-effort basis.

---

## 10. API Endpoints

The FastAPI backend exposes the following endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/sessions` | Create a new session. |
| POST | `/api/sessions/{id}/upload` | Upload video into a session. |
| GET | `/api/sessions/{id}/metadata` | Retrieve session metadata. |
| GET | `/api/sessions/{id}/reference-frame` | Retrieve the reference frame. |
| POST | `/api/sessions/{id}/roi/validate` | Validate ROI configuration. |
| PUT | `/api/sessions/{id}/roi` | Save ROI configuration. |
| GET | `/api/sessions/{id}/roi` | Retrieve ROI configuration. |
| POST | `/api/analyses` | Start video analysis. |
| GET | `/api/analyses/{id}/status` | Check analysis status. |
| GET | `/api/analyses/{id}/events` | Retrieve detected events. |
| POST | `/api/analyses/{id}/search` | Search relevant keyframes. |
| GET | `/api/sessions/{id}/video/original` | Retrieve original video. |
| GET | `/api/analyses/{id}/video` | Retrieve annotated video. |
| DELETE | `/api/sessions/{id}` | Delete a session. |

For interactive API testing, open:

`http://127.0.0.1:8000/api/docs`

The older `/api/videos/upload` endpoint is disabled and returns HTTP 410 Gone.

---

## 11. Configuration

The `config.py` file contains default parameters used by the video-processing components.

| Parameter | Default Value | Description |
|---|---:|---|
| Detection Confidence | 0.35 | Minimum confidence threshold for detections. |
| Loitering Threshold | 20 seconds | Default duration threshold for loitering. |
| Crowd Threshold | 5 | Default crowd threshold. |
| Frame Sampling | 1 | Default frame-sampling interval. |
| Motion Threshold | 0.01 | Motion detection threshold. |
| CLIP Similarity Threshold | 0.22 | Default semantic similarity threshold. |
| Maximum Search Results | 6 | Maximum number of semantic search results. |
| Deduplication Window | 2 seconds | Default event deduplication interval. |

These are default configuration values and may require calibration using representative CCTV footage.

---

## 12. Data Storage and Privacy

SENTINEL uses temporary session-based storage rather than permanent video storage.

Each uploaded video receives an isolated session directory.

The session may contain:

- Original uploaded video.
- Reference frame.
- Annotated video.
- Event exports.
- Extracted keyframes.
- Embeddings.
- Vector index.

### Session Cleanup

Temporary session data is removed through:

- Explicit session deletion.
- Cleanup after failed uploads or analysis.
- Automatic expiration based on the configured TTL.
- Cleanup during normal application shutdown.
- A stale-directory sweep during startup for files left by previous crashes.

Job and session metadata are maintained in process memory.

**Important privacy considerations:**

- Session IDs act as bearer capabilities. Do not share them publicly.
- A backend restart invalidates active sessions.
- Cleanup is best-effort and should not be treated as secure data erasure.
- Production deployment should include authentication, HTTPS, rate limiting, and appropriately configured CORS.
- Avoid uploading sensitive CCTV footage to a public repository.

---

## 13. Testing and Validation

Run the following checks from the project root.

### Run Search Tests

```bash
python -m unittest tests.test_search -v
```

### Check Python Compilation

```bash
python -m compileall -q backend video_processor.py event_engine.py detector.py
```

### Build the Frontend

```bash
cd frontend
npm run build
```

These checks help identify basic code and build errors.

Actual detection quality, tracking performance, event accuracy, and semantic search quality should also be validated using representative CCTV footage.

---

## 14. Current Limitations

- Detection performance depends on video quality, lighting, camera angle, and object visibility.
- Tracking may be affected by occlusion and crowded scenes.
- Event detection depends on correctly configured regions and tracking quality.
- CLIP similarity thresholds have not been empirically calibrated against a labelled CCTV dataset.
- CPU-based processing may be slower for long or high-resolution videos.
- Semantic indexing may require significant memory and processing resources.
- Cross-camera event tracking and identity recognition are not supported.
- Real-world deployment requires additional security, performance, and reliability testing.

---

## 15. Future Enhancements

Potential areas for further development include:

- Improved event classification and temporal reasoning.
- More robust tracking in crowded environments.
- Advanced event filtering and prioritization.
- Improved semantic search and retrieval accuracy.
- Optimized video processing for longer recordings.
- Better analytics and event visualization.
- Authentication and role-based access control.
- Scalable deployment for multiple surveillance cameras.
- Evaluation using labelled CCTV datasets.

---

## 16. License

This project is intended for educational and research purposes.

If you choose the MIT License, add a `LICENSE` file containing the MIT License text and update this section accordingly.

---

## 17. Acknowledgements

SENTINEL builds upon open-source technologies and research in computer vision, object tracking, video processing, and semantic retrieval.

Technologies and projects used include:

- Ultralytics YOLO
- ByteTrack
- OpenCV
- FastAPI
- React
- CLIP
- FAISS
- FFmpeg

---

**SENTINEL – Making CCTV Footage More Searchable, Understandable, and Actionable.**

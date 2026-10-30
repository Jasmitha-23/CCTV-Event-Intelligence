# SENTINEL
### CCTV Event Summarization & Temporal Intelligence

> **Make every frame mean something.**

SENTINEL is an intelligent surveillance analytics platform that transforms continuous CCTV footage into a **structured, queryable timeline of evidence-linked events and keyframes**.

Instead of manually reviewing hours of repetitive video, SENTINEL combines motion-guided compute filtering, persistent YOLO11 tracking, spatial ground-contact reasoning, temporal state machine event extraction, and a **hybrid CLIP + FAISS + YOLO metadata semantic search engine**.

---

## 🏛️ System Architecture

```text
Uploaded Surveillance Video
       │
       ▼
[MotionFilter (MOG2 / Frame-Diff)] ──(Static frame: bypass)──► Direct Pass
       │ (Active motion)
       ▼
[YOLO11 Detection + ByteTrack]
       │
       ▼
[Foot-Point Spatial ROI Analysis] ──► Suppress start-frame false entries
       │
       ▼
[Temporal Event Engine] ──► Entry, Exit, Loitering, Restricted Area, Crowding
       │
       ├─────────────────────────────────┬───────────────────────────────┐
       ▼                                 ▼                               ▼
[Keyframe Extraction]          [Annotated Video]             [Evidence Exports]
       │                          (.mp4 stream)                (JSON / CSV)
       ▼
[CLIP ViT-B-32 + FAISS Inner Product Index]
       │
       ▼
[Hybrid Retrieval Engine]
  • Natural Language Query Decomposition (Object / Zone / Activity)
  • YOLO Class & Active ROI Metadata Pre-filtering
  • Temporal Event Correlation Window (±5s)
  • Cosine Similarity Threshold Rejection (>0.22)
  • Temporal Cluster Deduplication (2.0s window)
       │
       ▼
[Streamlit Responsive Dashboard & Video Jump-to-Evidence]
```

---

## 🚀 Key Technical Features & Upgrades

### 1. Hybrid Semantic Search & Zero False-Positive Retrieval
- **Dual Query Decomposition**: Queries such as *"person entering restricted area"* are automatically split into structured filters (YOLO label: `person`, ROI: `Restricted_Area`, Activity: `entry`) and unstructured visual embeddings.
- **Threshold Rejection**: Prevents CLIP from hallucinating matches for absent objects. Unrelated queries return an explicit `NO MATCH` status rather than returning arbitrary top-K frames.
- **Unit Vector Inner Product (FAISS IndexFlatIP)**: Avoids double-normalization errors.
- **Temporal Deduplication**: Automatically deduplicates near-identical frames captured within a 2.0-second cluster, keeping only the highest-scoring keyframe.

### 2. High-Accuracy Ground-Contact ROI Reasoning
- **Foot-Point Detection**: Instead of bounding box centroids (which place coordinates in the upper torso), ROI membership calculates the bottom-center coordinate `((x1 + x2) // 2, y2)`. This accurately determines true floor/ground contact.
- **Start-Frame Boundary Suppression**: Tracks already positioned inside an ROI on video start are silently initialized without firing false entry or restricted area breach alerts.

### 3. Motion-Guided Inference Filtering
- Background subtraction (MOG2) identifies moving regions prior to YOLO execution, bypassing static, idle frames and saving significant compute.

### 4. Smooth, Responsive UI
- **Instant Keyboard Submit**: Form-wrapped search input allows hitting `Enter` to search instantly.
- **Quick-Query Chips**: One-click pills for frequent security checks (Person Entering, Restricted Area, Loitering, Crowds, Vehicles).
- **Synchronized Video Jump**: Clicking `▶ Jump to 00:15` jumps the embedded HTML5 video player to the exact second of the event.
- **Responsive Layout**: Designed with custom CSS, glassmorphism, responsive grid breakpoints, and Google Fonts (`Outfit`, `Space Grotesk`, `DM Mono`).

---

## 🎯 Calibrating the Semantic Search Threshold

In `config.py`, the default similarity threshold is configured as:
```python
SEARCH_SIMILARITY_THRESHOLD = 0.22
```

### Empirical Calibration Guidance:
For `clip-ViT-B-32`:
- **Genuinely matching content** (e.g. "person in red jacket" on a frame depicting a red jacket) typically yields cosine similarities between **0.24 and 0.38**.
- **Unrelated or absent content** (e.g. "car" or "spaceship" on an indoor corridor) typically yields cosine similarities between **0.10 and 0.20**.
- **Adjusting the Cutoff**: You can adjust this threshold dynamically using the sidebar slider in the web dashboard or by editing `config.py`.

---

## 🧪 Running the Unit Test Suite

The project includes an offline unit test suite covering 14 retrieval and parsing scenarios (mocking model weights for instantaneous execution):

```bash
python -m unittest tests/test_search.py
```

Expected output:
```text
..............
----------------------------------------------------------------------
Ran 14 tests in 0.134s

OK
```

---

## 💻 Running the Application

### 1. Direct Python Execution:
```bash
python -m streamlit run app.py
```

### 2. Streamlit CLI (if permitted on your system):
```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501` to access the dashboard.

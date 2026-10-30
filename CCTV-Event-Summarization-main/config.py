"""Scene configuration. Coordinates are pixel locations in the source video."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

# Edit these polygons to match your camera. They scale automatically from this
# 1280 x 720 reference layout to the uploaded video's resolution.
REFERENCE_SIZE = (1280, 720)
ROI_DEFINITIONS = {
    "Entrance_Area": [(0, 240), (380, 240), (380, 720), (0, 720)],
    "Main_Area": [(380, 120), (1050, 120), (1050, 720), (380, 720)],
    "Restricted_Area": [(1050, 180), (1280, 180), (1280, 720), (1050, 720)],
}

DEFAULT_CONFIDENCE = 0.35
DEFAULT_LOITER_SECONDS = 20.0
DEFAULT_CROWD_THRESHOLD = 5
DEFAULT_FRAME_SAMPLE = 1
DEFAULT_MOTION_THRESHOLD = 0.01
DEFAULT_MOTION_METHOD = "bg_sub"
PERSON_CLASS = 0
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
TARGET_CLASSES = {PERSON_CLASS: "person", **VEHICLE_CLASSES}

# ── Semantic Search Settings ────────────────────────────────────────────────
# Minimum CLIP cosine similarity (0.0–1.0) required before a keyframe is
# returned. Frames scoring below this are rejected as insufficiently relevant.
#
# NOTE: This default has NOT been empirically calibrated against a labelled
# CCTV dataset. For CLIP clip-ViT-B-32, text-image cosine similarity for
# genuinely matching content is typically 0.24–0.38; for unrelated content
# it is typically 0.10–0.22.  A value of 0.22 is a conservative starting
# point. To calibrate for your camera, follow the instructions in README.md.
SEARCH_SIMILARITY_THRESHOLD = 0.22

# Maximum number of distinct results returned per query (after deduplication).
SEARCH_MAX_RESULTS = 6

# Keyframes within this many seconds of each other are treated as near-
# duplicates; only the highest-scoring one is kept.
SEARCH_DEDUP_WINDOW_SECONDS = 2.0

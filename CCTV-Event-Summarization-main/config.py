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

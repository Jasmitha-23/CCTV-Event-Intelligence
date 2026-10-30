"""Unit tests for SENTINEL semantic search, query parsing, and hybrid retrieval.

Tests are designed to run completely offline with mocked CLIP model and FAISS/NumPy index.
"""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from summarizer import (
    _dedup_results,
    _filter_by_events,
    _filter_by_yolo_metadata,
    index_keyframes,
    parse_query,
    search_keyframes,
)


class TestQueryParser(unittest.TestCase):
    def test_parse_query_objects(self):
        """1. Parses object classes correctly."""
        res = parse_query("find a car and someone walking")
        self.assertIn("car", res["object_classes"])
        self.assertIn("person", res["object_classes"])
        self.assertTrue(res["is_structured"])

    def test_parse_query_rois(self):
        """2. Parses ROI names correctly."""
        res = parse_query("motion near entrance door and restricted area")
        self.assertIn("Entrance_Area", res["rois"])
        self.assertIn("Restricted_Area", res["rois"])
        self.assertTrue(res["is_structured"])

    def test_parse_query_activities(self):
        """3. Parses activities correctly."""
        res = parse_query("person loitering and crowd gathering")
        self.assertIn("loitering", res["activities"])
        self.assertIn("crowding", res["activities"])
        self.assertTrue(res["is_structured"])

    def test_parse_query_complex_structured(self):
        """4. Parses composite queries combining object, ROI, and activity."""
        res = parse_query("person entering restricted area")
        self.assertIn("person", res["object_classes"])
        self.assertIn("entry", res["activities"])
        self.assertIn("Restricted_Area", res["rois"])
        self.assertTrue(res["is_structured"])

    def test_parse_query_unstructured_visual(self):
        """5. Handles purely unstructured visual queries gracefully."""
        res = parse_query("red jacket with blue umbrella")
        self.assertEqual(res["object_classes"], [])
        self.assertEqual(res["rois"], [])
        self.assertEqual(res["activities"], [])
        self.assertFalse(res["is_structured"])


class TestHybridRetrievalFilters(unittest.TestCase):
    def setUp(self):
        self.keyframes = [
            {"keyframe_id": 0, "timestamp": 2.0, "labels": ["person"], "active_rois": ["Entrance_Area"]},
            {"keyframe_id": 1, "timestamp": 5.0, "labels": ["person", "car"], "active_rois": ["Main_Area"]},
            {"keyframe_id": 2, "timestamp": 12.0, "labels": ["person"], "active_rois": ["Restricted_Area"]},
        ]

    def test_filter_by_yolo_metadata_object(self):
        """6. YOLO metadata filter strictly enforces detected object classes."""
        # Querying for car should keep only keyframe 1
        filtered = _filter_by_yolo_metadata(self.keyframes, object_classes=["car"], rois=[])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["keyframe_id"], 1)

    def test_filter_by_yolo_metadata_roi(self):
        """7. YOLO metadata filter strictly enforces active ROIs."""
        filtered = _filter_by_yolo_metadata(self.keyframes, object_classes=[], rois=["Restricted_Area"])
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["keyframe_id"], 2)

    def test_filter_by_yolo_metadata_absent_object(self):
        """8. YOLO metadata filter returns empty list when object is absent."""
        filtered = _filter_by_yolo_metadata(self.keyframes, object_classes=["truck"], rois=[])
        self.assertEqual(filtered, [])

    def test_filter_by_events_matching(self):
        """9. Event filter matches keyframes within ±5 seconds of temporal event."""
        events = [
            {"event_type": "loitering", "start_time": "00:00:12", "end_time": "00:00:15", "roi": "Restricted_Area"}
        ]
        # Keyframe 2 at 12.0s is within ±5s of 12.0s (Keyframe 0 is at 2.0s, Keyframe 1 is at 5.0s)
        matched = _filter_by_events(self.keyframes, events, activities=["loitering"])
        self.assertIsNotNone(matched)
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["keyframe_id"], 2)

    def test_filter_by_events_missing_activity(self):
        """10. Event filter returns empty list if requested activity never happened."""
        events = [{"event_type": "entry", "start_time": "00:00:02"}]
        matched = _filter_by_events(self.keyframes, events, activities=["crowding"])
        self.assertEqual(matched, [])

    def test_dedup_results(self):
        """11. Deduplication discards near-duplicate timestamps within window."""
        candidates = [
            {"keyframe_id": 0, "timestamp": 4.0, "score": 0.85},
            {"keyframe_id": 1, "timestamp": 4.5, "score": 0.70},  # within 2s of 4.0 -> drop
            {"keyframe_id": 2, "timestamp": 8.0, "score": 0.65},  # kept
        ]
        deduped = _dedup_results(candidates, window_seconds=2.0)
        self.assertEqual(len(deduped), 2)
        self.assertEqual([d["keyframe_id"] for d in deduped], [0, 2])


class TestSearchKeyframesEndToEnd(unittest.TestCase):
    def test_search_empty_query(self):
        """12. Empty search string returns no_match with clear message."""
        res = search_keyframes("", index_source=None, meta_source=[])
        self.assertEqual(res["status"], "no_match")
        self.assertIn("empty", res["message"].lower())

    def test_search_threshold_rejection(self):
        """13. All similarity scores below threshold trigger NO MATCH."""
        # 2 keyframes
        meta = [
            {"keyframe_id": 0, "timestamp": 1.0, "image_path": "k0.jpg", "labels": ["person"], "active_rois": []},
            {"keyframe_id": 1, "timestamp": 5.0, "image_path": "k1.jpg", "labels": ["person"], "active_rois": []},
        ]
        # Mock CLIP model to return low similarity (e.g. 0.12)
        mock_model = MagicMock()
        mock_model.encode.return_value = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)

        # Mock embeddings array in numpy where cosine dot product is 0.12
        embeddings = np.array([
            [0.12, 0.99, 0.0],
            [0.10, 0.99, 0.0],
        ], dtype=np.float32)

        with tempfile.TemporaryDirectory() as tmpdir:
            npy_path = Path(tmpdir) / "keyframes_embeddings.npy"
            np.save(str(npy_path), embeddings)

            with patch("summarizer.get_clip_model", return_value=mock_model):
                res = search_keyframes(
                    "unrelated spaceship",
                    index_source=npy_path,
                    meta_source=meta,
                    similarity_threshold=0.22,
                )
                self.assertEqual(res["status"], "no_match")
                self.assertEqual(len(res["results"]), 0)
                self.assertIn("threshold", res["message"].lower())

    def test_search_successful_match(self):
        """14. High similarity match returns status='match' with sorted results."""
        meta = [
            {"keyframe_id": 0, "timestamp": 1.0, "image_path": "k0.jpg", "labels": ["person"], "active_rois": ["Entrance_Area"]},
            {"keyframe_id": 1, "timestamp": 5.0, "image_path": "k1.jpg", "labels": ["person"], "active_rois": ["Main_Area"]},
        ]
        mock_model = MagicMock()
        mock_model.encode.return_value = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)

        # Vector 0 dot product = 0.85, Vector 1 dot product = 0.40
        embeddings = np.array([
            [0.85, 0.52, 0.0],
            [0.40, 0.91, 0.0],
        ], dtype=np.float32)

        with tempfile.TemporaryDirectory() as tmpdir:
            npy_path = Path(tmpdir) / "keyframes_embeddings.npy"
            np.save(str(npy_path), embeddings)

            with patch("summarizer.get_clip_model", return_value=mock_model):
                res = search_keyframes(
                    "person in entrance",
                    index_source=npy_path,
                    meta_source=meta,
                    similarity_threshold=0.22,
                )
                self.assertEqual(res["status"], "match")
                self.assertGreater(len(res["results"]), 0)
                self.assertEqual(res["results"][0]["keyframe_id"], 0)
                self.assertAlmostEqual(res["results"][0]["score"], 0.85, places=2)


if __name__ == "__main__":
    unittest.main()

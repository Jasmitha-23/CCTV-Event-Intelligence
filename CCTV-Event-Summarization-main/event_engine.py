"""Temporal state machine that turns person tracks and ROIs into unique events."""

from __future__ import annotations

from dataclasses import asdict
from typing import Callable

from tracker import TrackState
from utils import format_timestamp


class EventEngine:
    def __init__(self, loiter_seconds: float, crowd_threshold: int, roi_rules: dict[str, dict] | None = None) -> None:
        self.loiter_seconds = loiter_seconds
        self.crowd_threshold = crowd_threshold
        self.roi_rules = roi_rules or {}
        self.events: list[dict] = []
        self._sequence = 0
        self.active_crowds: dict[str, dict] = {}
        self.max_people = 0

    def _add(self, event_type: str, start: float, end: float, object_id=None, object_class=None, roi="", confidence=0.0,
             maximum_people=None) -> None:
        self._sequence += 1
        cls_name = object_class if object_class is not None else ("person" if object_id is not None else "people")
        event = {"event_id": f"E{self._sequence:03d}", "event_type": event_type,
                 "start_time": format_timestamp(start), "end_time": format_timestamp(end),
                 "object_id": object_id, "object_class": cls_name,
                 "roi": roi, "duration_seconds": round(max(0, end - start), 2),
                 "confidence": round(confidence, 2)}
        if maximum_people is not None:
            event["maximum_people"] = maximum_people
        self.events.append(event)

    def update_person(self, track: TrackState, timestamp: float, current_rois: set[str]) -> None:
        entered = current_rois - track.roi_membership
        left = track.roi_membership - current_rois
        for roi in entered:
            track.roi_entered_at[roi] = timestamp
            category = self.roi_rules.get(roi, {}).get("category", "general")
            if category in {"restricted", "entrance", "exit"}:
                event_type = {"restricted": "restricted_entry", "entrance": "entry", "exit": "exit"}[category]
            else:
                event_type = "entry"
            self._add(event_type, timestamp, timestamp,
                      track.track_id, object_class=track.label, roi=roi, confidence=track.confidence)
        for roi in left:
            started = track.roi_entered_at.pop(roi, timestamp)
            if self.roi_rules.get(roi, {}).get("category") != "exit":
                self._add("exit", started, timestamp, track.track_id, object_class=track.label, roi=roi, confidence=track.confidence)
            track.loiter_reported.discard(roi)
        for roi in current_rois:
            start = track.roi_entered_at.get(roi, timestamp)
            threshold = float(self.roi_rules.get(roi, {}).get("loiter_seconds", self.loiter_seconds))
            if self.roi_rules.get(roi, {}).get("category") == "loitering" and timestamp - start >= threshold and roi not in track.loiter_reported:
                self._add("loitering", start, timestamp, track.track_id, object_class=track.label, roi=roi, confidence=track.confidence)
                track.loiter_reported.add(roi)
        track.roi_membership = current_rois

    def update_crowds(self, roi_counts: dict[str, int], timestamp: float) -> None:
        for roi, count in roi_counts.items():
            self.max_people = max(self.max_people, count)
            active = self.active_crowds.get(roi)
            threshold = int(self.roi_rules.get(roi, {}).get("crowd_threshold", self.crowd_threshold))
            if self.roi_rules.get(roi, {}).get("category") == "crowd" and count >= threshold:
                if active is None:
                    self.active_crowds[roi] = {"start": timestamp, "max": count}
                else:
                    active["max"] = max(active["max"], count)
            elif active is not None:
                self._add("crowding", active["start"], timestamp, roi=roi, maximum_people=active["max"])
                del self.active_crowds[roi]

    def finalize(self, timestamp: float) -> list[dict]:
        for roi, active in list(self.active_crowds.items()):
            self._add("crowding", active["start"], timestamp, roi=roi, maximum_people=active["max"])
            del self.active_crowds[roi]
        return self.events

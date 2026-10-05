"""In-memory history of persistent tracker identities."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TrackState:
    track_id: int
    label: str
    first_seen: float
    last_seen: float
    trajectory: list[tuple[int, int]] = field(default_factory=list)
    roi_membership: set[str] = field(default_factory=set)
    roi_entered_at: dict[str, float] = field(default_factory=dict)
    loiter_reported: set[str] = field(default_factory=set)
    confidence: float = 0.0


class TrackRegistry:
    def __init__(self) -> None:
        self.tracks: dict[int, TrackState] = {}

    def update(self, track_id: int, label: str, timestamp: float, centroid: tuple[int, int], confidence: float) -> TrackState:
        state = self.tracks.get(track_id)
        if state is None:
            state = TrackState(track_id, label, timestamp, timestamp)
            self.tracks[track_id] = state
        state.last_seen, state.confidence = timestamp, confidence
        state.trajectory.append(centroid)
        if len(state.trajectory) > 500:
            state.trajectory.pop(0)
        return state

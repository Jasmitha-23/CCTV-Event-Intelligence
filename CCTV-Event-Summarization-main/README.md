# SENTINEL
### CCTV Event Summarization & Temporal Intelligence

> **Make every frame mean something.**

SENTINEL is a Computer Vision system that turns continuous CCTV footage into a **structured timeline of meaningful events**.

Instead of asking someone to watch hours of footage and manually identify what happened, SENTINEL detects objects, maintains their identities over time, understands their presence within defined regions, extracts events such as **entry, exit, loitering and crowding**, and converts those events into a concise, traceable activity summary.

---

## The Problem

CCTV systems are excellent at recording what happened.

The difficult part is finding **what actually mattered**.

A surveillance video may contain thousands of frames but only a few meaningful moments:

- someone enters an area
- someone leaves
- a person stays unusually long
- a restricted area is entered
- a crowd begins to form

Manually finding these moments is slow, repetitive and difficult to scale.

### SENTINEL's approach

Rather than treating CCTV as a collection of individual frames, we treat it as a **continuous stream of events**.

```text
CCTV Video
    ↓
Object Detection
    ↓
Persistent Tracking
    ↓
Spatial + Temporal Reasoning
    ↓
Event Extraction
    ↓
Structured Event Log
    ↓
Human-Readable Summary

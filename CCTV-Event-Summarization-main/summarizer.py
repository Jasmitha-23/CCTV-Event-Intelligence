"""Build evidence-linked text from structured event records and hybrid semantic search."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

from config import (
    SEARCH_DEDUP_WINDOW_SECONDS,
    SEARCH_MAX_RESULTS,
    SEARCH_SIMILARITY_THRESHOLD,
)

logger = logging.getLogger(__name__)

# ── Global CLIP model cache ────────────────────────────────────────────────────
_CLIP_MODEL: Any = None

# ── Query-parsing keyword tables ───────────────────────────────────────────────
# Object classes that YOLO detects; keywords that imply each class.
_OBJECT_KEYWORDS: dict[str, list[str]] = {
    "person": [
        "person", "people", "human", "man", "woman", "individual",
        "figure", "pedestrian", "someone", "suspect", "intruder",
    ],
    "car": ["car", "automobile", "sedan", "hatchback", "vehicle"],
    "motorcycle": ["motorcycle", "motorbike", "bike", "moped", "scooter"],
    "bus": ["bus", "coach", "minibus"],
    "truck": ["truck", "lorry", "van", "pickup"],
}

# ROI names; keywords that imply each region.
_ROI_KEYWORDS: dict[str, list[str]] = {
    "Entrance_Area": ["entrance", "entry", "door", "gate", "entryway", "lobby"],
    "Main_Area": ["main", "central", "center", "centre", "middle", "floor"],
    "Restricted_Area": [
        "restricted", "forbidden", "off-limits", "secure", "no-entry",
        "restricted area", "off limits",
    ],
}

# Activity keywords mapping to temporal event types.
_ACTIVITY_KEYWORDS: dict[str, list[str]] = {
    "entry": ["entering", "enter", "coming in", "walking in", "going in", "arrived"],
    "exit": ["exiting", "exit", "leaving", "walking out", "going out", "departed"],
    "loitering": [
        "loitering", "loiter", "lingering", "linger", "staying",
        "standing around", "loitered", "waited", "hanging around",
    ],
    "crowding": [
        "crowd", "crowding", "crowded", "gathering", "group",
        "many people", "multiple people",
    ],
    "restricted_entry": [
        "restricted", "unauthorized", "entering restricted",
        "in restricted", "breached",
    ],
}


# ── Model helpers ──────────────────────────────────────────────────────────────

def get_clip_model(model_name: str = "clip-ViT-B-32") -> Any:
    """Lazy-load and cache the pre-trained CLIP model via sentence-transformers."""
    global _CLIP_MODEL
    if _CLIP_MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed. Run: pip install -r requirements.txt"
            ) from exc
        logger.info("Loading CLIP model %s …", model_name)
        _CLIP_MODEL = SentenceTransformer(model_name)
    return _CLIP_MODEL


# ── Summary builder (unchanged from original) ──────────────────────────────────

def build_summary(events: list[dict]) -> str:
    """Return a plain-English summary of structured surveillance events."""
    if not events:
        return "No configured entry, exit, loitering, crowding, or restricted-area events were detected."
    lines = [f"The analysis produced {len(events)} structured event(s)."]
    for e in events:
        roi = e["roi"].replace("_", " ")
        if e["event_type"] == "entry":
            lines.append(f"At {e['start_time']}, Person #{e['object_id']} entered {roi}.")
        elif e["event_type"] == "restricted_entry":
            lines.append(
                f"At {e['start_time']}, Person #{e['object_id']} entered the restricted area."
            )
        elif e["event_type"] == "exit":
            lines.append(f"At {e['start_time']}, Person #{e['object_id']} exited {roi}.")
        elif e["event_type"] == "loitering":
            lines.append(
                f"From {e['start_time']} to {e['end_time']}, Person #{e['object_id']} "
                f"remained in {roi} for {e['duration_seconds']:.0f} seconds, triggering loitering."
            )
        elif e["event_type"] == "crowding":
            lines.append(
                f"From {e['start_time']} to {e['end_time']}, crowd density in {roi} "
                f"reached {e.get('maximum_people', 0)} people."
            )
    return "\n\n".join(lines)


# ── Query parser ───────────────────────────────────────────────────────────────

def parse_query(query: str) -> dict[str, Any]:
    """
    Identify structured components in a natural-language query.

    Returns
    -------
    dict with keys:
        object_classes : list[str]  — YOLO class names mentioned
        rois           : list[str]  — ROI names mentioned
        activities     : list[str]  — activity/event types mentioned
        is_structured  : bool       — True when any structured component found
    """
    q = query.lower().strip()

    found_objects = [cls for cls, kws in _OBJECT_KEYWORDS.items() if any(kw in q for kw in kws)]
    found_rois = [roi for roi, kws in _ROI_KEYWORDS.items() if any(kw in q for kw in kws)]
    found_activities = [act for act, kws in _ACTIVITY_KEYWORDS.items() if any(kw in q for kw in kws)]

    return {
        "object_classes": found_objects,
        "rois": found_rois,
        "activities": found_activities,
        "is_structured": bool(found_objects or found_rois or found_activities),
    }


# ── Keyframe indexing ──────────────────────────────────────────────────────────

def index_keyframes(
    keyframes: list[dict],
    output_dir: Path | str,
    model_name: str = "clip-ViT-B-32",
) -> dict[str, Any]:
    """
    Embed extracted keyframes with CLIP (clip-ViT-B-32) and persist a FAISS
    IndexFlatIP (inner-product on unit vectors = cosine similarity).

    Each position in the index corresponds exactly to one entry in the saved
    ``keyframes_meta.json``.  Missing or unreadable images are skipped and
    never added to the index, keeping embedding–metadata alignment guaranteed.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    index_path = output_dir / "keyframes.faiss"
    meta_path  = output_dir / "keyframes_meta.json"
    npy_path   = output_dir / "keyframes_embeddings.npy"

    if not keyframes:
        with meta_path.open("w", encoding="utf-8") as fh:
            json.dump([], fh)
        return {
            "index_path": str(index_path),
            "meta_path": str(meta_path),
            "ready": False,
            "count": 0,
            "message": "No keyframes to index",
        }

    try:
        from PIL import Image

        model = get_clip_model(model_name)

        images: list[Any] = []
        valid_keyframes: list[dict] = []
        for kf in keyframes:
            img_p = Path(kf.get("image_path", ""))
            if not img_p.exists():
                logger.warning("Keyframe image missing — skipping: %s", img_p)
                continue
            try:
                img = Image.open(img_p).convert("RGB")
                images.append(img)
                valid_keyframes.append(kf)
            except Exception as img_err:
                logger.warning("Cannot open keyframe image %s: %s", img_p, img_err)

        if not images:
            with meta_path.open("w", encoding="utf-8") as fh:
                json.dump([], fh)
            return {
                "index_path": str(index_path),
                "meta_path": str(meta_path),
                "ready": False,
                "count": 0,
                "message": "All keyframe images are missing or unreadable",
            }

        # Encode with sentence-transformers CLIP.
        # normalize_embeddings=True produces L2-unit vectors suitable for
        # inner-product search (dot product == cosine similarity on unit vectors).
        embeddings = model.encode(
            images,
            batch_size=16,
            convert_to_numpy=True,
            normalize_embeddings=True,   # ← produces L2-normalized unit vectors
            show_progress_bar=False,
        )
        embeddings = np.ascontiguousarray(embeddings, dtype=np.float32)

        # Release PIL image handles to free memory
        for img in images:
            try:
                img.close()
            except Exception:
                pass

        # Verify alignment before persisting
        if len(embeddings) != len(valid_keyframes):
            raise RuntimeError(
                f"Embedding count {len(embeddings)} != "
                f"metadata count {len(valid_keyframes)} — index aborted"
            )

        # Persist metadata (only successfully embedded keyframes)
        with meta_path.open("w", encoding="utf-8") as fh:
            json.dump(valid_keyframes, fh, indent=2)

        # Build FAISS IndexFlatIP.
        # IMPORTANT: embeddings are already L2-normalized by sentence-transformers.
        # Calling faiss.normalize_L2() again would double-normalize and corrupt
        # the cosine similarity calculation — do NOT call it here.
        has_faiss = False
        try:
            import faiss

            dim = embeddings.shape[1]
            faiss_index = faiss.IndexFlatIP(dim)
            faiss_index.add(embeddings)   # embeddings already unit-norm
            faiss.write_index(faiss_index, str(index_path))
            has_faiss = True
            logger.info(
                "FAISS index written: %d vectors, dim=%d → %s",
                len(valid_keyframes), dim, index_path,
            )
        except ImportError:
            logger.warning("FAISS not available — saving NumPy fallback index")
            np.save(str(npy_path), embeddings)

        return {
            "index_path": str(index_path) if has_faiss else str(npy_path),
            "meta_path": str(meta_path),
            "ready": True,
            "count": len(valid_keyframes),
            "has_faiss": has_faiss,
        }

    except Exception as exc:
        logger.error("index_keyframes failed: %s", exc, exc_info=True)
        # Fall back to saving raw metadata so event-based features still work
        with meta_path.open("w", encoding="utf-8") as fh:
            json.dump(keyframes, fh, indent=2)
        return {
            "index_path": str(index_path),
            "meta_path": str(meta_path),
            "ready": False,
            "count": len(keyframes),
            "error": str(exc),
        }


# ── Internal search helpers ───────────────────────────────────────────────────

def _parse_event_timestamp(ts_str: str) -> float:
    """Convert 'HH:MM:SS' event timestamp string to seconds."""
    try:
        parts = str(ts_str).split(":")
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except (ValueError, IndexError, AttributeError):
        return 0.0


def _filter_by_events(
    keyframes: list[dict],
    events: list[dict],
    activities: list[str],
) -> list[dict] | None:
    """
    Return keyframes that fall within ±5 s of a recorded temporal event
    matching the requested activity types.

    Returns
    -------
    list[dict]  — matched keyframes (may be empty if no events match)
    None        — if no activity filtering was requested
    """
    if not activities or not events:
        return None

    activity_to_event_types: dict[str, list[str]] = {
        "entry":           ["entry", "restricted_entry"],
        "exit":            ["exit"],
        "loitering":       ["loitering"],
        "crowding":        ["crowding"],
        "restricted_entry": ["restricted_entry"],
    }

    event_timestamps: list[float] = []
    for activity in activities:
        for ev in events:
            if ev.get("event_type") in activity_to_event_types.get(activity, []):
                event_timestamps.append(_parse_event_timestamp(ev.get("start_time", "0:0:0")))

    if not event_timestamps:
        return []   # Activity queried but no matching events exist

    window = 5.0
    return [
        kf for kf in keyframes
        if any(abs(kf.get("timestamp", 0) - et) <= window for et in event_timestamps)
    ]


def _filter_by_yolo_metadata(
    keyframes: list[dict],
    object_classes: list[str],
    rois: list[str],
) -> list[dict] | None:
    """
    Hard-filter keyframes using YOLO detection metadata.

    Filters on:
      - ``labels``      : set of detected class names stored per keyframe
      - ``active_rois`` : ROI names that contained at least one detection

    Returns None when no structured filter was requested (caller should use
    all keyframes).  Returns an empty list when the filter is requested but
    nothing passes — the caller must return NO_MATCH immediately.
    """
    if not object_classes and not rois:
        return None

    filtered: list[dict] = []
    for kf in keyframes:
        kf_labels = {lbl.lower() for lbl in kf.get("labels", [])}
        kf_rois   = {r.lower() for r in kf.get("active_rois", [])}

        # Object class filter (must contain at least one requested class)
        if object_classes and not any(cls.lower() in kf_labels for cls in object_classes):
            continue

        # ROI filter (must have a detection inside at least one requested ROI)
        if rois and not any(roi.lower() in kf_rois for roi in rois):
            continue

        filtered.append(kf)

    return filtered


def _dedup_results(
    results: list[dict],
    window_seconds: float = SEARCH_DEDUP_WINDOW_SECONDS,
) -> list[dict]:
    """
    Remove near-duplicate keyframes that are within ``window_seconds`` of
    an already-accepted result.  Input must be sorted by score descending;
    the highest-scoring frame in each temporal cluster is kept.
    """
    deduped: list[dict] = []
    for item in results:
        ts = item.get("timestamp", 0.0)
        if not any(abs(ts - kept.get("timestamp", 0.0)) <= window_seconds for kept in deduped):
            deduped.append(item)
    return deduped


# ── Primary search entry-point ─────────────────────────────────────────────────

def search_keyframes(
    query: str,
    index_source: str | Path | Any,
    meta_source: str | Path | list[dict],
    top_k: int = SEARCH_MAX_RESULTS,
    model_name: str = "clip-ViT-B-32",
    similarity_threshold: float = SEARCH_SIMILARITY_THRESHOLD,
    events: list[dict] | None = None,
) -> dict[str, Any]:
    """
    Hybrid semantic + metadata search over indexed CCTV keyframes.

    Retrieval pipeline
    ------------------
    1. Parse query to detect object classes, ROI names, and activity types.
    2. **Event-based retrieval**: if activity keywords are found, restrict the
       candidate pool to keyframes near recorded temporal events.  If no
       matching events exist in the video, return NO_MATCH immediately.
    3. **YOLO metadata filter**: if an object class or ROI is named, hard-filter
       the candidate pool to keyframes where YOLO actually detected that
       class/ROI.  If nothing survives the filter, return NO_MATCH immediately.
    4. **CLIP visual similarity**: encode the query with CLIP, search the FAISS
       (or NumPy fallback) index, and apply the similarity threshold.  Frames
       below the threshold are rejected; the system does NOT force results.
    5. **Deduplication**: remove near-duplicate frames within a temporal window.
    6. Return at most ``top_k`` results.

    Return value
    ------------
    dict with keys:
        status         : "match" | "no_match" | "error"
        results        : list[dict]  (empty unless status == "match")
        message        : str         (human-readable explanation)
        query_analysis : dict        (parsed query components)
        search_method  : str         (which path was taken)
    """
    _NO_MATCH_BASE = {
        "status": "no_match",
        "results": [],
        "message": "",
        "query_analysis": {},
        "search_method": "none",
    }
    _ERROR_BASE = {
        "status": "error",
        "results": [],
        "message": "",
        "query_analysis": {},
        "search_method": "none",
    }

    # ── Validate query ─────────────────────────────────────────────────────────
    if not query or not query.strip():
        return {**_NO_MATCH_BASE, "message": "Empty query — please enter a search term."}
    query = query.strip()

    # ── Parse structured components ────────────────────────────────────────────
    parsed = parse_query(query)

    # ── Load keyframe metadata ─────────────────────────────────────────────────
    if isinstance(meta_source, (str, Path)):
        p = Path(meta_source)
        if not p.exists():
            return {
                **_ERROR_BASE,
                "message": (
                    "Keyframe metadata file not found. "
                    "The video may not have been fully processed yet."
                ),
            }
        try:
            with open(p, "r", encoding="utf-8") as fh:
                keyframes: list[dict] = json.load(fh)
        except Exception as exc:
            return {**_ERROR_BASE, "message": f"Could not read keyframe metadata: {exc}"}
    elif isinstance(meta_source, list):
        keyframes = list(meta_source)
    else:
        return {**_ERROR_BASE, "message": "Invalid metadata source — expected a file path or list."}

    if not keyframes:
        return {
            **_NO_MATCH_BASE,
            "message": "No keyframes were indexed for this video.",
            "query_analysis": parsed,
        }

    # ── Step 1: Event-based candidate filtering ────────────────────────────────
    event_candidates: list[dict] | None = None
    if parsed["activities"] and events:
        event_candidates = _filter_by_events(keyframes, events, parsed["activities"])
        if event_candidates is not None and len(event_candidates) == 0:
            act_desc = ", ".join(parsed["activities"])
            return {
                **_NO_MATCH_BASE,
                "message": (
                    f"No '{act_desc}' events were recorded in this video. "
                    f"The temporal event log does not contain any activity matching your query."
                ),
                "query_analysis": parsed,
                "search_method": "event_lookup",
            }

    search_pool: list[dict] = event_candidates if event_candidates is not None else keyframes

    # ── Step 2: YOLO metadata hard-filter ────────────────────────────────────
    metadata_filtered: list[dict] | None = None
    if parsed["object_classes"] or parsed["rois"]:
        metadata_filtered = _filter_by_yolo_metadata(
            search_pool, parsed["object_classes"], parsed["rois"]
        )
        if metadata_filtered is not None and len(metadata_filtered) == 0:
            obj_desc = (
                ", ".join(f"'{c}'" for c in parsed["object_classes"])
                if parsed["object_classes"]
                else "the requested objects"
            )
            roi_desc = (
                " in " + ", ".join(r.replace("_", " ") for r in parsed["rois"])
                if parsed["rois"]
                else ""
            )
            return {
                **_NO_MATCH_BASE,
                "message": (
                    f"YOLO object detection found no {obj_desc}{roi_desc} "
                    f"in any keyframe of this video. "
                    f"The searched object class is absent from the footage."
                ),
                "query_analysis": parsed,
                "search_method": "yolo_metadata",
            }

    # Resolved candidate pool: metadata-filtered > event-filtered > all keyframes
    candidates: list[dict] = (
        metadata_filtered if (metadata_filtered is not None and metadata_filtered)
        else search_pool
    )

    # Build the set of candidate positions in the full keyframes list
    # (keyframes list == FAISS index positions after index_keyframes())
    candidate_id_set: set = {
        kf.get("keyframe_id", kf.get("frame_index", id(kf))) for kf in candidates
    }
    candidate_indices: list[int] = [
        i for i, kf in enumerate(keyframes)
        if kf.get("keyframe_id", kf.get("frame_index", id(kf))) in candidate_id_set
    ]

    if not candidate_indices:
        return {
            **_NO_MATCH_BASE,
            "message": "No candidate keyframes remaining after filtering.",
            "query_analysis": parsed,
        }

    # ── Step 3: CLIP query encoding ───────────────────────────────────────────
    try:
        model = get_clip_model(model_name)
    except RuntimeError as exc:
        return {**_ERROR_BASE, "message": f"CLIP model failed to load: {exc}"}

    try:
        query_emb = model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,   # produces a unit vector
            show_progress_bar=False,
        )
        # shape: (1, dim), dtype float32
        query_vec = np.ascontiguousarray(query_emb, dtype=np.float32)
    except Exception as exc:
        return {**_ERROR_BASE, "message": f"Query encoding failed: {exc}"}

    # ── Step 4: Vector search (FAISS or NumPy fallback) ───────────────────────
    raw_scores: list[float] = []
    raw_indices: list[int] = []
    search_method = "clip"

    # Try FAISS
    faiss_index = None
    try:
        import faiss as _faiss

        if isinstance(index_source, (str, Path)):
            ip = Path(index_source)
            if ip.exists() and ip.suffix == ".faiss":
                try:
                    faiss_index = _faiss.read_index(str(ip))
                except Exception as faiss_err:
                    logger.warning("FAISS index load failed (%s) — trying NumPy", faiss_err)
        elif hasattr(index_source, "search"):
            faiss_index = index_source
    except ImportError:
        faiss_index = None

    if faiss_index is not None:
        # Over-fetch to give the threshold filter enough material
        k_fetch = min(top_k * 4, faiss_index.ntotal)
        # query_vec is already L2-normalized; do NOT call faiss.normalize_L2 again
        scores_arr, indices_arr = faiss_index.search(query_vec, k_fetch)
        candidate_set = set(candidate_indices)
        for score, idx in zip(scores_arr[0], indices_arr[0]):
            idx_int = int(idx)
            if idx_int in candidate_set:
                raw_scores.append(float(score))
                raw_indices.append(idx_int)
        search_method = "faiss+clip"
    else:
        # NumPy fallback
        npy_path: Path | None = None
        if isinstance(index_source, (str, Path)):
            p = Path(index_source)
            if p.suffix == ".npy" and p.exists():
                npy_path = p
            else:
                candidate_npy = p.parent / "keyframes_embeddings.npy"
                if candidate_npy.exists():
                    npy_path = candidate_npy

        embeddings_np: np.ndarray | None = None
        if npy_path and npy_path.exists():
            try:
                embeddings_np = np.load(str(npy_path)).astype(np.float32)
            except Exception as npy_err:
                return {**_ERROR_BASE, "message": f"Could not load NumPy embeddings: {npy_err}"}
        else:
            # Last resort: re-encode candidate images on the fly
            from PIL import Image

            live_imgs: list[Any] = []
            live_kfs: list[dict] = []
            for kf in candidates:
                pp = Path(kf.get("image_path", ""))
                if pp.exists():
                    try:
                        live_imgs.append(Image.open(pp).convert("RGB"))
                        live_kfs.append(kf)
                    except Exception:
                        pass
            if not live_imgs:
                return {
                    **_NO_MATCH_BASE,
                    "message": "No valid keyframe images are accessible for comparison.",
                    "query_analysis": parsed,
                }
            try:
                enc = model.encode(
                    live_imgs,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                    show_progress_bar=False,
                )
                for img in live_imgs:
                    try:
                        img.close()
                    except Exception:
                        pass
            except Exception as enc_err:
                return {**_ERROR_BASE, "message": f"Image encoding failed: {enc_err}"}

            scores_live = np.dot(enc, query_vec.T).flatten()
            above = [
                (float(scores_live[i]), live_kfs[i])
                for i in range(len(live_kfs))
                if scores_live[i] >= similarity_threshold
            ]
            above.sort(key=lambda x: x[0], reverse=True)
            deduped = _dedup_results(
                [
                    {**kf, "score": sc}
                    for sc, kf in above
                ],
            )[:top_k]
            if not deduped:
                return {
                    **_NO_MATCH_BASE,
                    "message": _no_match_message(query, parsed, similarity_threshold),
                    "query_analysis": parsed,
                    "search_method": "numpy+clip (reencoded)",
                }
            return {
                "status": "match",
                "results": deduped,
                "message": f"Found {len(deduped)} relevant frame(s).",
                "query_analysis": parsed,
                "search_method": "numpy+clip (reencoded)",
            }

        # Use loaded embeddings restricted to candidate indices
        if embeddings_np is not None:
            valid_cand = [i for i in candidate_indices if i < len(embeddings_np)]
            if not valid_cand:
                return {
                    **_NO_MATCH_BASE,
                    "message": "Candidate keyframe indices exceed embedding array — index may be stale.",
                    "query_analysis": parsed,
                }
            cand_embs = embeddings_np[valid_cand]           # (N, dim)
            scores_np = np.dot(cand_embs, query_vec.T).flatten()
            raw_scores = scores_np.tolist()
            raw_indices = valid_cand
            search_method = "numpy+clip"

    # ── Step 5: Threshold filtering ────────────────────────────────────────────
    above_threshold = [
        (score, idx)
        for score, idx in zip(raw_scores, raw_indices)
        if score >= similarity_threshold and 0 <= idx < len(keyframes)
    ]

    if not above_threshold:
        return {
            **_NO_MATCH_BASE,
            "message": _no_match_message(query, parsed, similarity_threshold),
            "query_analysis": parsed,
            "search_method": search_method,
        }

    # Sort by score descending
    above_threshold.sort(key=lambda x: x[0], reverse=True)

    # Build result dicts
    scored: list[dict] = []
    for score, idx in above_threshold[: top_k * 2]:
        item = dict(keyframes[idx])
        item["score"] = round(score, 4)
        scored.append(item)

    # Deduplicate then cap
    final = _dedup_results(scored)[:top_k]

    return {
        "status": "match",
        "results": final,
        "message": (
            f"Found {len(final)} relevant frame(s) "
            f"(CLIP similarity ≥ {similarity_threshold:.2f})."
        ),
        "query_analysis": parsed,
        "search_method": search_method,
    }


def _no_match_message(query: str, parsed: dict, threshold: float) -> str:
    """Compose a clear NO_MATCH explanation."""
    if parsed.get("object_classes"):
        classes = ", ".join(f"'{c}'" for c in parsed["object_classes"])
        return (
            f"No keyframes containing {classes} met the minimum CLIP similarity "
            f"threshold of {threshold:.2f}. "
            f"This strongly suggests the queried content is absent, "
            f"or not visually distinctive enough in this footage."
        )
    return (
        f"No keyframes were sufficiently similar to '{query}' "
        f"(threshold: {threshold:.2f}). "
        f"The query may refer to content not present in the video, "
        f"or the query could be more specific."
    )
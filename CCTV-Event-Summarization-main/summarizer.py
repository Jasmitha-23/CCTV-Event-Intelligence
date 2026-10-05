"""Build evidence-linked text solely from structured event records and semantic vector search."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

# Global cache for the CLIP model to prevent reloading weights across multiple user queries
_CLIP_MODEL = None


def get_clip_model(model_name: str = "clip-ViT-B-32"):
    """Lazy-load and cache the pre-trained CLIP model via sentence-transformers."""
    global _CLIP_MODEL
    if _CLIP_MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed. Please run: pip install -r requirements.txt"
            ) from exc
        _CLIP_MODEL = SentenceTransformer(model_name)
    return _CLIP_MODEL


def build_summary(events: list[dict]) -> str:
    """Original summary builder based on structured events."""
    if not events:
        return "No configured entry, exit, loitering, crowding, or restricted-area events were detected."
    lines = [f"The analysis produced {len(events)} structured event(s)."]
    for e in events:
        roi = e["roi"].replace("_", " ")
        if e["event_type"] == "entry":
            lines.append(f"At {e['start_time']}, Person #{e['object_id']} entered {roi}.")
        elif e["event_type"] == "restricted_entry":
            lines.append(f"At {e['start_time']}, Person #{e['object_id']} entered the restricted area.")
        elif e["event_type"] == "exit":
            lines.append(f"At {e['start_time']}, Person #{e['object_id']} exited {roi}.")
        elif e["event_type"] == "loitering":
            lines.append(f"From {e['start_time']} to {e['end_time']}, Person #{e['object_id']} remained in {roi} for {e['duration_seconds']:.0f} seconds, triggering loitering.")
        elif e["event_type"] == "crowding":
            lines.append(f"From {e['start_time']} to {e['end_time']}, crowd density in {roi} reached {e.get('maximum_people', 0)} people.")
    return "\n\n".join(lines)


def index_keyframes(
    keyframes: list[dict],
    output_dir: Path | str,
    model_name: str = "clip-ViT-B-32",
) -> dict[str, Any]:
    """
    Embed extracted keyframes using a lightweight pre-trained CLIP model (clip-ViT-B-32)
    and store vectors in a local FAISS index with metadata.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    index_path = output_dir / "keyframes.faiss"
    meta_path = output_dir / "keyframes_meta.json"
    npy_path = output_dir / "keyframes_embeddings.npy"

    if not keyframes:
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump([], f)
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

        images = []
        valid_keyframes = []
        for kf in keyframes:
            img_p = Path(kf["image_path"])
            if img_p.exists():
                images.append(Image.open(img_p).convert("RGB"))
                valid_keyframes.append(kf)

        if not images:
            with meta_path.open("w", encoding="utf-8") as f:
                json.dump([], f)
            return {"index_path": str(index_path), "meta_path": str(meta_path), "ready": False, "count": 0}

        # Embed images using CLIP; normalize_embeddings=True produces unit vectors for cosine similarity
        embeddings = model.encode(
            images,
            batch_size=16,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        embeddings = np.ascontiguousarray(embeddings, dtype=np.float32)

        # Save metadata
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump(valid_keyframes, f, indent=2)

        # Build and store FAISS index
        has_faiss = False
        try:
            import faiss
            dim = embeddings.shape[1]
            faiss_index = faiss.IndexFlatIP(dim)
            faiss.normalize_L2(embeddings)
            faiss_index.add(embeddings)
            faiss.write_index(faiss_index, str(index_path))
            has_faiss = True
        except ImportError:
            np.save(str(npy_path), embeddings)

        return {
            "index_path": str(index_path) if has_faiss else str(npy_path),
            "meta_path": str(meta_path),
            "ready": True,
            "count": len(valid_keyframes),
            "has_faiss": has_faiss,
        }
    except Exception as exc:
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump(keyframes, f, indent=2)
        return {
            "index_path": str(index_path),
            "meta_path": str(meta_path),
            "ready": False,
            "count": len(keyframes),
            "error": str(exc),
        }


def search_keyframes(
    query: str,
    index_source: str | Path | Any,
    meta_source: str | Path | list[dict],
    top_k: int = 4,
    model_name: str = "clip-ViT-B-32",
) -> list[dict]:
    """
    Encode user text query with CLIP and perform cosine similarity search against frame vectors in FAISS index.
    Returns list of top-matching keyframe dicts with scores and timestamps.
    """
    if not query or not query.strip():
        return []

    # Load metadata
    if isinstance(meta_source, (str, Path)):
        p = Path(meta_source)
        if not p.exists():
            return []
        with open(p, "r", encoding="utf-8") as f:
            keyframes = json.load(f)
    elif isinstance(meta_source, list):
        keyframes = meta_source
    else:
        return []

    if not keyframes:
        return []

    model = get_clip_model(model_name)
    query_emb = model.encode(
        [query.strip()],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    query_vec = np.ascontiguousarray(query_emb, dtype=np.float32)

    k = min(top_k, len(keyframes))
    results = []

    # Search FAISS index if available
    index = None
    try:
        import faiss
        if isinstance(index_source, (str, Path)):
            p = Path(index_source)
            if p.exists() and p.suffix == ".faiss":
                index = faiss.read_index(str(p))
        elif hasattr(index_source, "search"):
            index = index_source
    except ImportError:
        index = None

    if index is not None:
        import faiss
        faiss.normalize_L2(query_vec)
        scores, indices = index.search(query_vec, k)
        for score, idx in zip(scores[0], indices[0]):
            if 0 <= idx < len(keyframes):
                item = dict(keyframes[idx])
                item["score"] = float(score)
                item["similarity_pct"] = f"{max(0.0, float(score)) * 100:.1f}%"
                results.append(item)
    else:
        # Fallback to direct numpy cosine similarity
        npy_path = None
        if isinstance(index_source, (str, Path)) and Path(index_source).suffix == ".npy":
            npy_path = Path(index_source)
        elif isinstance(index_source, (str, Path)) and Path(index_source).parent.joinpath("keyframes_embeddings.npy").exists():
            npy_path = Path(index_source).parent.joinpath("keyframes_embeddings.npy")

        if npy_path and npy_path.exists():
            embeddings = np.load(str(npy_path))
        else:
            from PIL import Image
            imgs = [Image.open(kf["image_path"]).convert("RGB") for kf in keyframes if Path(kf["image_path"]).exists()]
            if not imgs:
                return []
            embeddings = model.encode(imgs, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)

        scores = np.dot(embeddings, query_vec.T).flatten()
        top_indices = np.argsort(scores)[::-1][:k]
        for idx in top_indices:
            if 0 <= idx < len(keyframes):
                item = dict(keyframes[idx])
                s = float(scores[idx])
                item["score"] = s
                item["similarity_pct"] = f"{max(0.0, s) * 100:.1f}%"
                results.append(item)

    return results
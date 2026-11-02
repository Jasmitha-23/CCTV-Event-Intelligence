"""Streamlit dashboard for SENTINEL · CCTV Intelligence & Temporal Event Summarization.

Smooth, responsive, evidence-linked computer vision intelligence dashboard.
"""

from __future__ import annotations

import json
from pathlib import Path
import time

import streamlit as st

from config import (
    DATA_DIR,
    DEFAULT_CONFIDENCE,
    DEFAULT_CROWD_THRESHOLD,
    DEFAULT_FRAME_SAMPLE,
    DEFAULT_LOITER_SECONDS,
    DEFAULT_MOTION_THRESHOLD,
    OUTPUT_DIR,
    SEARCH_DEDUP_WINDOW_SECONDS,
    SEARCH_MAX_RESULTS,
    SEARCH_SIMILARITY_THRESHOLD,
)
from summarizer import build_summary, search_keyframes
from utils import ensure_directories, format_timestamp, video_metadata
from video_processor import process_video

st.set_page_config(
    page_title="SENTINEL · CCTV Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Dynamic, Smooth & Responsive Styling ──────────────────────────────────────
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:ital,wght@0,400;0,500;1,400&family=Outfit:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --ink: #f4f7ff;
    --muted: #94a5c4;
    --line: rgba(162, 181, 218, 0.16);
    --panel: #111a2e;
    --panel-glow: rgba(22, 34, 62, 0.72);
    --electric: #6d7cff;
    --aqua: #51e0c3;
    --amber: #fbb040;
    --coral: #ff5e7e;
    --radius-lg: 20px;
    --radius-md: 14px;
    --radius-sm: 8px;
}

html, body, [class*="css"] {
    font-family: 'Outfit', 'Space Grotesk', system-ui, -apple-system, sans-serif;
    color: var(--ink);
    scroll-behavior: smooth;
}

[data-testid="stAppViewContainer"] {
    background: radial-gradient(ellipse 75% 55% at 94% -10%, #342b6b 0%, transparent 68%),
                radial-gradient(ellipse 55% 42% at 6% 6%, #0f394c 0%, transparent 65%),
                #070b16;
    color: var(--ink);
}

[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1440px;
    padding: 1.8rem 2.4rem 4.5rem;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0c1426 0%, #070b16 100%);
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] * {
    color: #eaf0ff !important;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
    color: #92a2be !important;
}
[data-testid="stSidebar"] h2 {
    font-size: 0.88rem !important;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: #b0bdf7 !important;
    margin-top: 1.4rem !important;
}

/* Hero / Brand banner */
.brand {
    position: relative;
    overflow: hidden;
    padding: 2.8rem 3rem 2.5rem;
    border: 1px solid rgba(157, 176, 255, 0.22);
    border-radius: 28px;
    background: linear-gradient(132deg, rgba(22, 33, 62, 0.95), rgba(15, 21, 44, 0.9));
    box-shadow: 0 24px 70px rgba(0, 0, 0, 0.35);
    margin-bottom: 2rem;
    backdrop-filter: blur(14px);
    transition: transform 0.3s ease, border-color 0.3s ease;
}
.brand:hover {
    border-color: rgba(157, 176, 255, 0.38);
}
.brand::after {
    content: '';
    position: absolute;
    width: 460px;
    height: 460px;
    right: -160px;
    top: -270px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(93, 111, 255, 0.45), transparent 70%);
    pointer-events: none;
}
.brand > * {
    position: relative;
    z-index: 1;
}
.kicker {
    font-family: 'DM Mono', monospace;
    font-size: 0.74rem;
    letter-spacing: 0.18em;
    color: var(--aqua);
    margin-bottom: 0.9rem;
    text-transform: uppercase;
}
.brand h1 {
    font-size: clamp(2.2rem, 4.5vw, 4rem);
    letter-spacing: -0.06em;
    line-height: 1.0;
    margin: 0;
    font-weight: 800;
    color: #f8faff;
}
.brand p {
    font-size: 1.05rem;
    max-width: 680px;
    line-height: 1.65;
    color: #b8c4dc;
    margin: 1.1rem 0 0;
}
.signal {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin-top: 1.6rem;
    padding: 0.45rem 0.85rem;
    border: 1px solid rgba(81, 224, 195, 0.3);
    border-radius: 99px;
    background: rgba(81, 224, 195, 0.09);
    color: #a7f3e2;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
}
.dot {
    width: 8px;
    height: 8px;
    background: var(--aqua);
    border-radius: 50%;
    box-shadow: 0 0 14px var(--aqua);
    animation: pulse-dot 2s infinite ease-in-out;
}
@keyframes pulse-dot {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.3); opacity: 0.6; }
}

/* Section titles */
.section-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.16em;
    color: #8c9cbf;
    text-transform: uppercase;
    margin: 2.2rem 0 0.55rem;
}
.section-title {
    font-size: 1.48rem;
    letter-spacing: -0.04em;
    font-weight: 700;
    margin: 0 0 1rem;
    color: #f7f9ff;
}

/* Metric cards */
[data-testid="stMetric"] {
    padding: 1.15rem 1.25rem;
    background: linear-gradient(140deg, rgba(22, 34, 60, 0.85), rgba(14, 21, 38, 0.85));
    border: 1px solid var(--line);
    border-radius: 18px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
    min-height: 110px;
    transition: transform 0.2s ease, border-color 0.2s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-color: rgba(109, 124, 255, 0.4);
}
[data-testid="stMetric"] label {
    color: #92a4c5 !important;
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
[data-testid="stMetricValue"] {
    font-size: 1.75rem !important;
    color: #f7f9ff !important;
    font-weight: 700 !important;
    letter-spacing: -0.04em;
}

/* File Uploader */
[data-testid="stFileUploader"] {
    padding: 1.4rem;
    border: 1px dashed rgba(130, 151, 208, 0.45);
    border-radius: 20px;
    background: rgba(17, 26, 48, 0.65);
    backdrop-filter: blur(10px);
    transition: border-color 0.25s ease;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--aqua);
}
[data-testid="stFileUploader"] section {
    background: transparent !important;
}

/* Buttons */
.stButton > button, [data-testid="stDownloadButton"] > button {
    width: 100%;
    min-height: 48px;
    border: 1px solid rgba(148, 165, 255, 0.38) !important;
    border-radius: 14px !important;
    background: linear-gradient(110deg, #6574ff, #475be8) !important;
    box-shadow: 0 10px 24px rgba(62, 76, 220, 0.26) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    color: #ffffff !important;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 30px rgba(62, 76, 220, 0.4) !important;
    border-color: #bcc6ff !important;
}
.stButton > button:active, [data-testid="stDownloadButton"] > button:active {
    transform: translateY(0);
}
[data-testid="stDownloadButton"] > button {
    background: rgba(22, 33, 58, 0.88) !important;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.18) !important;
}
[data-testid="stDownloadButton"] > button:hover {
    background: rgba(44, 58, 96, 0.94) !important;
}

/* Cards & Components */
.result-card {
    background: linear-gradient(145deg, rgba(20, 31, 56, 0.85), rgba(13, 20, 38, 0.85));
    border: 1px solid rgba(162, 181, 218, 0.18);
    border-radius: 18px;
    padding: 1.15rem;
    margin-bottom: 1.2rem;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.24);
    transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s ease, box-shadow 0.25s ease;
    backdrop-filter: blur(10px);
}
.result-card:hover {
    transform: translateY(-4px);
    border-color: rgba(81, 224, 195, 0.45);
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.38);
}
.badge-score {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.65rem;
    border-radius: 99px;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
}
.badge-high {
    background: rgba(81, 224, 195, 0.14);
    border: 1px solid rgba(81, 224, 195, 0.35);
    color: #51e0c3;
}
.badge-med {
    background: rgba(109, 124, 255, 0.14);
    border: 1px solid rgba(109, 124, 255, 0.35);
    color: #9cb1ff;
}
.tag-badge {
    display: inline-block;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #d8e2f8;
    font-size: 0.74rem;
    margin-right: 0.35rem;
    margin-top: 0.35rem;
}
.zone-badge {
    display: inline-block;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    background: rgba(251, 176, 64, 0.12);
    border: 1px solid rgba(251, 176, 64, 0.3);
    color: #fcd289;
    font-size: 0.74rem;
    margin-right: 0.35rem;
    margin-top: 0.35rem;
}

/* Event ledger rows */
.event-row {
    display: flex;
    gap: 1.1rem;
    align-items: center;
    padding: 1rem 1.25rem;
    margin: 0.6rem 0;
    border: 1px solid var(--line);
    border-radius: 14px;
    background: rgba(17, 26, 48, 0.75);
    transition: transform 0.18s ease, border-color 0.18s ease;
}
.event-row:hover {
    transform: translateX(4px);
    border-color: rgba(109, 124, 255, 0.4);
}
.event-time {
    font-family: 'DM Mono', monospace;
    color: var(--aqua);
    font-size: 0.82rem;
    min-width: 72px;
    font-weight: 500;
}
.event-type {
    font-weight: 600;
    font-size: 0.95rem;
    color: #f4f7ff;
}
.event-meta {
    color: #94a5c4;
    font-size: 0.85rem;
    margin-left: auto;
}

/* Tabs styling */
[data-testid="stTabs"] {
    border-bottom: 1px solid var(--line);
}
button[data-baseweb="tab"] {
    font-family: 'Outfit', sans-serif !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
    color: #92a4c5 !important;
    padding: 0.8rem 1.4rem !important;
    transition: color 0.2s ease !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #51e0c3 !important;
    border-bottom-color: #51e0c3 !important;
}

.loader-note {
    padding: 1rem 1.2rem;
    border: 1px solid rgba(81, 224, 195, 0.28);
    border-radius: 14px;
    background: rgba(20, 68, 70, 0.3);
    color: #c8fff3;
    font-size: 0.92rem;
    font-weight: 500;
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

@media (max-width: 768px) {
    .block-container { padding: 1rem 1.1rem 3rem; }
    .brand { padding: 2rem 1.5rem; border-radius: 20px; }
    .brand h1 { font-size: 2.2rem; }
    .event-row { align-items: flex-start; flex-wrap: wrap; }
    .event-meta { margin-left: 0; width: 100%; margin-top: 0.2rem; }
}
</style>""",
    unsafe_allow_html=True,
)

ensure_directories(DATA_DIR, OUTPUT_DIR)

# ── Brand Header ──────────────────────────────────────────────────────────────
st.markdown(
    """<section class='brand'>
    <div class='kicker'>SENTINEL · INTELLIGENT CCTV SURVEILLANCE & TEMPORAL RETRIEVAL</div>
    <h1>Make every frame<br>mean something.</h1>
    <p>Transform raw CCTV streams into verified activity signals, persistent trajectories, and natural-language evidence-linked keyframes your security team can act on immediately.</p>
    <div class='signal'><span class='dot'></span> PRIVACY-FIRST VIDEO ANALYSIS WORKFLOW</div>
</section>""",
    unsafe_allow_html=True,
)

# ── Sidebar Controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Surveillance parameters")
    confidence = st.slider("YOLO detection confidence", 0.1, 0.9, DEFAULT_CONFIDENCE, 0.05,
                           help="Minimum confidence threshold for YOLO11 detector.")
    loiter = st.slider("Loitering threshold (seconds)", 5, 120, int(DEFAULT_LOITER_SECONDS),
                       help="Time a person must remain in a zone before triggering a loitering alert.")
    crowd = st.slider("Crowd threshold (people)", 2, 30, DEFAULT_CROWD_THRESHOLD,
                      help="Number of people inside a single ROI to trigger a crowd alert.")
    sampling = st.select_slider("Frame evaluation step", options=[1, 2, 3, 5, 10], value=DEFAULT_FRAME_SAMPLE,
                                help="Evaluate every Nth frame to balance speed and accuracy.")
    motion_thresh = st.slider("Motion threshold (keyframe filter)", 0.0, 0.05, float(DEFAULT_MOTION_THRESHOLD), 0.002, format="%.3f",
                              help="Bypasses YOLO inference when motion ratio is below threshold, saving compute.")

    st.markdown("<hr style='margin:1.4rem 0;'>", unsafe_allow_html=True)
    st.header("Semantic search settings")
    search_threshold_ui = st.slider(
        "CLIP similarity cutoff",
        0.10, 0.45, float(SEARCH_SIMILARITY_THRESHOLD), 0.01,
        format="%.2f",
        help="Cosine similarity threshold for rejecting false positives. Matching text-image typically scores >0.24; unrelated content scores <0.20.",
    )
    st.caption("Configured ROIs: Entrance_Area, Main_Area, Restricted_Area (scale to footage resolution).")

# ── Section 01: Source Video Upload ───────────────────────────────────────────
st.markdown("<div class='section-label'>01 / Footage ingestion</div><h2 class='section-title'>Upload surveillance footage</h2>", unsafe_allow_html=True)

st.info("Video processing is available through the temporary-session backend in the React application. The legacy Streamlit uploader is disabled because it wrote uploaded footage to persistent project storage.")
upload = None

if upload:
    source = DATA_DIR / f"upload_{int(time.time())}_{upload.name}"
    source.write_bytes(upload.getbuffer())
    try:
        meta = video_metadata(source)
        st.markdown(
            f"<div class='loader-note'><span>⚡</span> "
            f"SOURCE FOOTAGE VERIFIED &nbsp;·&nbsp; {meta['width']} × {meta['height']} &nbsp;·&nbsp; "
            f"{meta['fps']:.0f} FPS &nbsp;·&nbsp; {meta['frame_count']:,} FRAMES &nbsp;·&nbsp; "
            f"DURATION: {format_timestamp(meta['duration'])}</div>",
            unsafe_allow_html=True,
        )

        if st.button("🚀 Begin Intelligent Video Analysis", type="primary", use_container_width=True):
            run_dir = OUTPUT_DIR / f"run_{int(time.time())}"
            bar = st.progress(0, text="Initializing analysis engine…")
            stage = st.empty()
            status = st.status("Analyzing CCTV footage", expanded=True)
            status.write("• Initializing video stream and spatial ROI polygons")
            loader_state = {"last_message": ""}

            def update_loader(value, message):
                bar.progress(value, text=message)
                stage.caption(f"{value:.0%} processed")
                if message != loader_state["last_message"]:
                    status.write(f"• {message}")
                    loader_state["last_message"] = message

            try:
                result = process_video(
                    source,
                    run_dir,
                    confidence,
                    loiter,
                    crowd,
                    sampling,
                    update_loader,
                    motion_threshold=motion_thresh,
                )
                status.update(label="Analysis complete", state="complete", expanded=False)
                st.session_state.result = result
                st.session_state.video_seek_time = 0
                st.session_state.search_result = {}
                st.session_state.search_query_text = ""
                st.session_state.last_searched_query = ""

            except Exception as exc:
                status.update(label="Analysis failed", state="error", expanded=True)
                st.error(f"Analysis encountered an error: {exc}")

    except ValueError as exc:
        st.error(str(exc))

# ── Render Post-Analysis Dashboard ─────────────────────────────────────────────
result = st.session_state.get("result")
if result:
    st.markdown("<div class='section-label'>02 / Intelligence snapshot</div><h2 class='section-title'>Key surveillance metrics</h2>", unsafe_allow_html=True)
    cols = st.columns(5)
    metrics_data = [
        ("Total Events", len(result["events"])),
        ("Persons Detected", result["persons"]),
        ("Peak Crowd Density", result["maximum_crowd"]),
        ("Footage Duration", format_timestamp(result["metadata"]["duration"])),
        ("Processing Time", f"{result['processing_seconds']:.1f}s"),
    ]
    for col, (label, val) in zip(cols, metrics_data):
        col.metric(label, val)

    if result.get("motion_stats"):
        stats = result["motion_stats"]
        st.caption(
            f"⚡ Motion Filter Efficiency: {stats.get('passed', 0):,} active keyframes evaluated · "
            f"{stats.get('bypassed', 0):,} static frames bypassed ({stats.get('saved_ratio', 0.0):.1%} compute saved)"
        )

    # ── Section 03: Video Player with Jump Feedback ────────────────────────────
    st.markdown("<div class='section-label'>03 / Visual evidence</div><h2 class='section-title'>Annotated surveillance stream</h2>", unsafe_allow_html=True)

    seek_time = int(st.session_state.get("video_seek_time", 0))
    if seek_time > 0:
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(
                f"<div class='signal' style='margin-bottom:0.9rem;'>"
                f"<span class='dot'></span> JUMPED TO KEYFRAME TIMESTAMP: <strong>{format_timestamp(seek_time)}</strong> ({seek_time}s)"
                f"</div>",
                unsafe_allow_html=True,
            )
        with c2:
            if st.button("↺ Reset to 00:00", key="reset_video_seek", use_container_width=True):
                st.session_state["video_seek_time"] = 0
                st.rerun()

    st.video(str(result["video"]), start_time=seek_time)

    # ── Section 04: Hybrid Semantic Vector Search ──────────────────────────────
    st.markdown(
        "<div class='section-label'>04 / Natural language retrieval</div>"
        "<h2 class='section-title'>Semantic keyframe search</h2>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Search keyframes using natural English. "
        "Powered by a hybrid pipeline: **CLIP (clip-ViT-B-32) + FAISS inner-product + YOLO metadata filtering + Temporal event linking**. "
        "Strict cosine threshold rejection eliminates false positives when queried items are absent."
    )

    # Form enables pressing Enter to search smoothly
    with st.form("search_form", clear_on_submit=False):
        s_col1, s_col2 = st.columns([5, 1])
        with s_col1:
            query_input = st.text_input(
                "Natural Language Search",
                value=st.session_state.get("search_query_text", ""),
                placeholder="e.g. 'person entering', 'car', 'person in dark clothing', 'loitering near door'...",
                label_visibility="collapsed",
            )
        with s_col2:
            search_submitted = st.form_submit_button("Search Footage", type="primary", use_container_width=True)

    # Quick Search Suggestion Chips
    st.markdown("<div style='font-size:0.8rem; color:#8c9cbf; margin-top:0.2rem; margin-bottom:0.5rem;'>💡 Suggested quick searches:</div>", unsafe_allow_html=True)
    chip_cols = st.columns(5)
    chip_queries = [
        ("🚶 Person Entering", "person entering"),
        ("🛑 Restricted Area", "person in restricted area"),
        ("⏳ Loitering Alert", "person loitering"),
        ("👥 Crowd Gathering", "crowd of people"),
        ("🚗 Vehicle / Car", "car or vehicle"),
    ]
    clicked_chip = None
    for col, (chip_label, chip_val) in zip(chip_cols, chip_queries):
        with col:
            if st.button(chip_label, key=f"btn_chip_{chip_val}", use_container_width=True):
                clicked_chip = chip_val

    # Determine active query
    active_query = (clicked_chip or (query_input.strip() if query_input else ""))
    trigger_search = (search_submitted and active_query) or bool(clicked_chip)

    if trigger_search:
        st.session_state["search_query_text"] = active_query
        st.session_state["last_searched_query"] = active_query
        try:
            with st.spinner(f"Retrieving keyframes for '{active_query}'..."):
                search_res = search_keyframes(
                    active_query,
                    index_source=result.get("faiss_index"),
                    meta_source=result.get("keyframes_meta") or result.get("keyframes", []),
                    top_k=SEARCH_MAX_RESULTS,
                    similarity_threshold=search_threshold_ui,
                    events=result.get("events", []),
                )
                st.session_state["search_result"] = search_res
        except Exception as exc:
            st.error(f"Semantic search error: {exc}")

    # Display Search Results
    search_result = st.session_state.get("search_result", {})
    if search_result:
        last_q = st.session_state.get("search_query_text", "")
        st.markdown(f"**Query:** *\"{last_q}\"*")

        qa = search_result.get("query_analysis", {})
        if qa.get("is_structured"):
            parts = []
            if qa.get("object_classes"):
                parts.append(f"Objects: {', '.join(qa['object_classes'])}")
            if qa.get("rois"):
                parts.append(f"Zones: {', '.join(r.replace('_', ' ') for r in qa['rois'])}")
            if qa.get("activities"):
                parts.append(f"Activities: {', '.join(qa['activities'])}")
            st.caption(f"Structured Query Decomposition: {' · '.join(parts)} · Method: {search_result.get('search_method', 'N/A')}")

        status = search_result.get("status")

        if status == "match":
            matches = search_result.get("results", [])
            st.success(search_result.get("message", f"Found {len(matches)} matching keyframe(s)."))

            # Display cards in a clean 3-column responsive grid
            for row_start in range(0, len(matches), 3):
                row_matches = matches[row_start : row_start + 3]
                cols = st.columns(len(row_matches))
                for idx_in_row, match in enumerate(row_matches):
                    idx = row_start + idx_in_row
                    with cols[idx_in_row]:
                        st.markdown("<div class='result-card'>", unsafe_allow_html=True)
                        img_p = match.get("image_path")
                        if img_p and Path(img_p).exists():
                            st.image(img_p, use_container_width=True)

                        ts = int(round(match.get("timestamp", 0)))
                        time_disp = match.get("start_time", format_timestamp(ts))
                        score = match.get("score", 0.0)

                        badge_class = "badge-high" if score >= 0.28 else "badge-med"
                        st.markdown(
                            f"<div style='display:flex; justify-content:space-between; align-items:center; margin:0.6rem 0;'>"
                            f"<span style='font-weight:700; font-size:1.05rem;'>⏱ {time_disp}</span>"
                            f"<span class='badge-score {badge_class}'>● CLIP {score:.3f}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

                        tags_html = ""
                        for lbl in match.get("labels", []):
                            tags_html += f"<span class='tag-badge'>🏷️ {lbl}</span>"
                        for roi in match.get("active_rois", []):
                            tags_html += f"<span class='zone-badge'>📍 {roi.replace('_', ' ')}</span>"
                        if tags_html:
                            st.markdown(f"<div style='margin-bottom:0.75rem;'>{tags_html}</div>", unsafe_allow_html=True)

                        if st.button(f"▶ Jump to {time_disp}", key=f"jump_btn_{idx}", use_container_width=True):
                            st.session_state["video_seek_time"] = ts
                            st.rerun()

                        st.markdown("</div>", unsafe_allow_html=True)

        elif status == "no_match":
            st.warning(f"**NO MATCH** — {search_result.get('message', 'No keyframes matched your query.')}")

        elif status == "error":
            st.error(f"**Search error** — {search_result.get('message', 'An error occurred during retrieval.')}")

    elif st.session_state.get("search_query_text") and not search_result:
        st.info("Submit your search or select a suggested topic to retrieve keyframes.")

    # ── Section 05: Deep-Dive Intelligence Tabs ────────────────────────────────
    st.markdown("<div class='section-label'>05 / Deep-dive intelligence</div><h2 class='section-title'>Detailed surveillance ledger & analytics</h2>", unsafe_allow_html=True)

    tab_timeline, tab_analytics, tab_exports = st.tabs([
        "📋 Event Timeline & Brief",
        "⚡ Pipeline & Motion Analytics",
        "💾 Structured Data & Exports",
    ])

    with tab_timeline:
        st.markdown("<h4 style='color:#f1f5ff; margin-top:0.4rem;'>Automated activity summary</h4>", unsafe_allow_html=True)
        st.write(build_summary(result["events"]))

        st.markdown("<h4 style='color:#f1f5ff; margin-top:1.2rem;'>Chronological event ledger</h4>", unsafe_allow_html=True)
        if result["events"]:
            for e in result["events"]:
                e_type = e["event_type"].replace("_", " ").title()
                roi = e["roi"].replace("_", " ") if e.get("roi") else "Global"
                obj_str = f"ID #{e['object_id']}" if e.get("object_id") is not None else ""
                dur = f"({e['duration_seconds']:.1f}s)" if e.get("duration_seconds") else ""
                st.markdown(
                    f"<div class='event-row'>"
                    f"<span class='event-time'>{e['start_time']}</span>"
                    f"<span class='event-type'>{e_type}</span>"
                    f"<span class='event-meta'>{roi} · {obj_str} {dur} · Conf {e.get('confidence', 0.0):.2f}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No security events were triggered for this video.")

    with tab_analytics:
        st.markdown("<h4 style='color:#f1f5ff; margin-top:0.4rem;'>Motion filter compute savings</h4>", unsafe_allow_html=True)
        stats = result.get("motion_stats", {})
        saved_ratio = stats.get("saved_ratio", 0.0)
        st.progress(min(max(saved_ratio, 0.0), 1.0), text=f"Compute saved: {saved_ratio:.1%}")
        
        a_cols = st.columns(3)
        a_cols[0].metric("Evaluated Frames", f"{stats.get('evaluated', 0):,}")
        a_cols[1].metric("Passed (Active Motion)", f"{stats.get('passed', 0):,}")
        a_cols[2].metric("Bypassed (Static)", f"{stats.get('bypassed', 0):,}")

        st.caption(
            "Motion-guided background subtraction filters static frames before running YOLO, "
            "reducing CPU/GPU load without missing critical activity."
        )

    with tab_exports:
        st.markdown("<h4 style='color:#f1f5ff; margin-top:0.4rem;'>Export evidence package</h4>", unsafe_allow_html=True)
        d_cols = st.columns(3)
        for col, (label, key, mime) in zip(
            d_cols,
            [
                ("↓ Event Data (JSON)", "json", "application/json"),
                ("↓ Event Data (CSV)", "csv", "text/csv"),
                ("↓ Annotated Video (MP4)", "video", "video/mp4"),
            ],
        ):
            with col:
                st.download_button(
                    label,
                    data=result[key].read_bytes(),
                    file_name=result[key].name,
                    mime=mime,
                    use_container_width=True,
                )

        st.markdown("<h4 style='color:#f1f5ff; margin-top:1.2rem;'>Raw event records (JSON)</h4>", unsafe_allow_html=True)
        if result["events"]:
            st.code(json.dumps(result["events"], indent=2), language="json")
        else:
            st.info("No event records available to display.")

else:
    st.caption("Upload a surveillance video clip above, tune parameters in the sidebar, and start analysis.")

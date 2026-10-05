"""Streamlit dashboard for CCTV event-centric temporal summarization."""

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
)
from summarizer import build_summary, search_keyframes
from utils import ensure_directories, format_timestamp, video_metadata
from video_processor import process_video

st.set_page_config(page_title="SENTINEL · CCTV Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root{--ink:#f4f7ff;--muted:#91a1bd;--line:rgba(162,181,218,.16);--panel:#111a2e;--electric:#6d7cff;--aqua:#51e0c3}
html,body,[class*="css"]{font-family:'Space Grotesk',Inter,system-ui,sans-serif}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse 70% 52% at 93% -8%,#34306d 0%,transparent 65%),radial-gradient(ellipse 50% 38% at 7% 8%,#123b50 0%,transparent 65%),#080d19;color:var(--ink)}
[data-testid="stHeader"]{background:transparent}.block-container{max-width:1440px;padding:1.6rem 2.3rem 4.5rem}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0d1527 0%,#080d19 100%);border-right:1px solid var(--line)}
[data-testid="stSidebar"] *{color:#e9efff!important}[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#91a1bd!important}
[data-testid="stSidebar"] h2{font-size:.86rem!important;text-transform:uppercase;letter-spacing:.13em;color:#aebbf6!important;margin-top:1.5rem!important}
.brand{position:relative;overflow:hidden;padding:2.6rem 2.7rem 2.25rem;border:1px solid rgba(157,176,255,.22);border-radius:28px;background:linear-gradient(128deg,rgba(22,32,62,.96),rgba(16,22,46,.88));box-shadow:0 24px 80px rgba(0,0,0,.28);margin-bottom:1.8rem}
.brand:after{content:'';position:absolute;width:420px;height:420px;right:-170px;top:-290px;border-radius:50%;background:radial-gradient(circle,rgba(93,111,255,.55),transparent 68%);pointer-events:none}.brand>*{position:relative;z-index:1}.kicker{font-family:'DM Mono',monospace;font-size:.72rem;letter-spacing:.16em;color:var(--aqua);margin-bottom:1.1rem}.brand h1{font-size:clamp(2.1rem,4.4vw,4rem);letter-spacing:-.075em;line-height:.94;margin:0;max-width:750px;color:#f7f9ff}.brand p{font-size:1rem;max-width:670px;line-height:1.7;color:#b5c0d7;margin:1.25rem 0 0}.signal{display:inline-flex;align-items:center;gap:.45rem;margin-top:1.65rem;padding:.44rem .75rem;border:1px solid rgba(81,224,195,.26);border-radius:99px;background:rgba(81,224,195,.08);color:#a7f3e2;font-family:'DM Mono',monospace;font-size:.68rem}.dot{width:7px;height:7px;background:var(--aqua);border-radius:50%;box-shadow:0 0 15px var(--aqua)}
.section-label{font-family:'DM Mono',monospace;font-size:.7rem;letter-spacing:.14em;color:#8696ba;text-transform:uppercase;margin:2rem 0 .65rem}.section-title{font-size:1.42rem;letter-spacing:-.045em;margin:0 0 1rem;color:#f5f7ff}
[data-testid="stMetric"]{padding:1.15rem 1.2rem;background:linear-gradient(135deg,rgba(24,35,63,.9),rgba(15,23,42,.9));border:1px solid var(--line);border-radius:17px;box-shadow:inset 0 1px rgba(255,255,255,.04);min-height:112px}
[data-testid="stMetric"] label{color:#94a5c4!important;font-family:'DM Mono',monospace;font-size:.67rem!important;letter-spacing:.07em;text-transform:uppercase}[data-testid="stMetricValue"]{font-size:1.7rem!important;color:#f6f8ff!important;font-weight:600!important;letter-spacing:-.05em}
[data-testid="stFileUploader"]{padding:1.25rem;border:1px dashed rgba(130,151,208,.42);border-radius:18px;background:rgba(18,28,50,.62)}[data-testid="stFileUploader"] section{background:transparent!important}
.stButton>button,[data-testid="stDownloadButton"]>button{width:100%;min-height:48px;border:1px solid rgba(148,165,255,.35)!important;border-radius:13px!important;background:linear-gradient(105deg,#6877ff,#4a5ee8)!important;box-shadow:0 12px 26px rgba(62,76,220,.28)!important;transition:transform .18s ease,box-shadow .18s ease!important}
.stButton>button:hover,[data-testid="stDownloadButton"]>button:hover{transform:translateY(-2px);box-shadow:0 16px 32px rgba(62,76,220,.42)!important;border-color:#abb5ff!important}.stButton>button *,[data-testid="stDownloadButton"]>button *,.stButton>button,[data-testid="stDownloadButton"]>button{color:#fff!important;font-family:'Space Grotesk',sans-serif!important;font-weight:700!important}
[data-testid="stDownloadButton"]>button{background:rgba(24,35,63,.84)!important;box-shadow:none!important;text-align:left!important}[data-testid="stDownloadButton"]>button:hover{background:rgba(48,62,103,.94)!important;box-shadow:none!important}
.loader-note{padding:1rem 1.1rem;border:1px solid rgba(81,224,195,.25);border-radius:13px;background:rgba(24,73,73,.28);color:#c9fff3;font-size:.92rem}.event-row{display:flex;gap:1rem;align-items:center;padding:.9rem 1rem;margin:.5rem 0;border:1px solid var(--line);border-radius:13px;background:rgba(17,26,46,.72)}.event-time{font-family:'DM Mono',monospace;color:var(--aqua);font-size:.78rem;min-width:68px}.event-type{font-weight:700;color:#f1f5ff}.event-meta{color:#96a6c2;font-size:.88rem;margin-left:auto}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid var(--line);border-radius:15px;overflow:hidden}hr{border-color:var(--line)!important}.stAlert{border-radius:14px!important}.stCaption{color:#90a0bb!important}
[data-testid="stExpander"]{border:1px solid var(--line)!important;border-radius:16px!important;background:rgba(17,26,46,.72)!important;margin-bottom:1rem!important;overflow:hidden;transition:border-color .2s ease,box-shadow .2s ease}
[data-testid="stExpander"]:hover{border-color:rgba(81,224,195,.4)!important;box-shadow:0 6px 20px rgba(0,0,0,.22)}
[data-testid="stExpander"] summary{font-family:'Space Grotesk',sans-serif!important;font-weight:600!important;font-size:1.02rem!important;color:#f1f5ff!important;padding:.95rem 1.15rem!important}
[data-testid="stExpander"] summary:hover{color:var(--aqua)!important}
[data-testid="stExpander"] [data-testid="stExpanderDetails"]{padding:1.15rem 1.35rem!important;background:rgba(12,18,34,.55)!important;border-top:1px solid var(--line)!important}
@media(max-width:700px){.block-container{padding:1rem 1rem 3rem}.brand{padding:2rem 1.4rem;border-radius:20px}.brand h1{font-size:2.35rem}.event-row{align-items:flex-start;flex-wrap:wrap}.event-meta{margin-left:0;width:100%}}
</style>""", unsafe_allow_html=True)
ensure_directories(DATA_DIR, OUTPUT_DIR)
st.markdown("""<section class='brand'><div class='kicker'>SENTINEL / EVENT INTELLIGENCE</div><h1>Make every frame<br>mean something.</h1><p>Transform raw CCTV footage into verified activity signals, persistent trajectories, and a timeline your team can act on.</p><div class='signal'><span class='dot'></span> READY FOR ANALYSIS</div></section>""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Analysis settings")
    confidence = st.slider("Detection confidence", .1, .9, DEFAULT_CONFIDENCE, .05)
    loiter = st.slider("Loitering threshold (seconds)", 5, 120, int(DEFAULT_LOITER_SECONDS))
    crowd = st.slider("Crowd threshold (people)", 2, 30, DEFAULT_CROWD_THRESHOLD)
    sampling = st.select_slider("Analyze every Nth frame", options=[1, 2, 3, 5, 10], value=DEFAULT_FRAME_SAMPLE)
    motion_thresh = st.slider("Motion threshold (keyframe filter)", 0.0, 0.05, float(DEFAULT_MOTION_THRESHOLD), 0.002, format="%.3f",
                              help="Filter out low-motion frames before YOLO inference to save compute.")
    st.caption("ROI polygons are editable in config.py and scale to the uploaded video.")

st.markdown("<div class='section-label'>01 / Source footage</div><h2 class='section-title'>Bring in a surveillance clip</h2>", unsafe_allow_html=True)
upload = st.file_uploader("Drop an MP4, AVI, MOV, or MKV file", type=["mp4", "avi", "mov", "mkv"], label_visibility="visible")
if upload:
    source = DATA_DIR / f"upload_{int(time.time())}_{upload.name}"
    source.write_bytes(upload.getbuffer())
    try:
        meta = video_metadata(source)
        st.markdown(f"<div class='loader-note'>VIDEO READY &nbsp;·&nbsp; {meta['width']} × {meta['height']} &nbsp;·&nbsp; {meta['fps']:.0f} FPS &nbsp;·&nbsp; {meta['frame_count']:,} FRAMES &nbsp;·&nbsp; {format_timestamp(meta['duration'])}</div>", unsafe_allow_html=True)
        if st.button("Analyze video", type="primary", use_container_width=True):
            run_dir = OUTPUT_DIR / f"run_{int(time.time())}"
            st.markdown("<div class='loader-note'>Your video is being analysed. This workspace remains active while detections, trajectories and temporal events are processed.</div>", unsafe_allow_html=True)
            bar = st.progress(0, text="Preparing analysis…")
            stage = st.empty()
            status = st.status("Starting analysis", expanded=True)
            status.write("• Checking video stream and metadata")
            loader_state = {"last_message": ""}

            def update_loader(value, message):
                bar.progress(value, text=message)
                stage.caption(f"{value:.0%} complete")
                if message != loader_state["last_message"]:
                    status.write(f"• {message}")
                    loader_state["last_message"] = message
            try:
                result = process_video(
                    source, run_dir, confidence, loiter, crowd, sampling,
                    update_loader, motion_threshold=motion_thresh
                )
                status.update(label="Analysis complete", state="complete", expanded=False)
                st.session_state.result = result
                st.session_state.video_seek_time = 0
                st.session_state.search_matches = []
                st.session_state.search_query_text = ""
                st.session_state.last_searched_query = ""
            except Exception as exc:
                status.update(label="Analysis stopped", state="error", expanded=True)
                st.error(f"Analysis failed: {exc}")
    except ValueError as exc:
        st.error(str(exc))

result = st.session_state.get("result")
if result:
    st.markdown("<div class='section-label'>02 / Intelligence snapshot</div><h2 class='section-title'>What happened</h2>", unsafe_allow_html=True)
    cols = st.columns(5)
    for column, label, value in zip(cols, ["Total Events", "Persons Detected", "Maximum Crowd", "Video Duration", "Processing Time"],
                                    [len(result['events']), result['persons'], result['maximum_crowd'], format_timestamp(result['metadata']['duration']), f"{result['processing_seconds']:.1f}s"]):
        column.metric(label, value)

    if result.get("motion_stats"):
        stats = result["motion_stats"]
        st.caption(f"⚡ Motion Filter Efficiency: {stats.get('passed', 0):,} active keyframes processed · {stats.get('bypassed', 0):,} frames bypassed ({stats.get('saved_ratio', 0.0):.1%} compute saved)")

    st.markdown("<div class='section-label'>03 / Visual evidence</div><h2 class='section-title'>Annotated footage</h2>", unsafe_allow_html=True)
    seek_time = int(st.session_state.get("video_seek_time", 0))
    if seek_time > 0:
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(f"<div class='signal' style='margin-bottom:0.8rem;'><span class='dot'></span> JUMPED TO TIMESTAMP <strong>{format_timestamp(seek_time)}</strong> ({seek_time}s)</div>", unsafe_allow_html=True)
        with c2:
            if st.button("↺ Reset to 00:00", key="reset_video_seek"):
                st.session_state["video_seek_time"] = 0
                st.rerun()

    st.video(str(result["video"]), start_time=seek_time)

    # Semantic Vector Search UI
    st.markdown("<div class='section-label'>04 / Semantic vector search</div><h2 class='section-title'>Natural language frame retrieval</h2>", unsafe_allow_html=True)
    st.caption("Search keyframes using plain English queries (e.g. 'person in red jacket', 'car entering', 'person lingering near door', 'crowd gathering'). Powered by pre-trained CLIP (clip-ViT-B-32) and local FAISS vector index.")

    s_col1, s_col2 = st.columns([5, 1])
    with s_col1:
        query_val = st.text_input(
            "Natural Language Search",
            value=st.session_state.get("search_query_text", ""),
            placeholder="Type query to find keyframe moments (e.g. 'person entering', 'car', 'person wearing dark clothes')...",
            label_visibility="collapsed",
        )
    with s_col2:
        search_btn = st.button("Search Footage", type="primary", use_container_width=True)

    active_query = query_val.strip() if query_val else ""
    if (search_btn or (active_query and active_query != st.session_state.get("last_searched_query", ""))) and active_query:
        st.session_state["search_query_text"] = active_query
        st.session_state["last_searched_query"] = active_query
        try:
            with st.spinner("Searching semantic keyframe vectors with CLIP & FAISS..."):
                search_res = search_keyframes(
                    active_query,
                    index_source=result.get("faiss_index"),
                    meta_source=result.get("keyframes_meta") or result.get("keyframes", []),
                    top_k=4,
                )
                st.session_state["search_matches"] = search_res
        except Exception as exc:
            st.error(f"Semantic search error: {exc}")

    search_matches = st.session_state.get("search_matches", [])
    if search_matches:
        st.markdown(f"**Top search matches for:** *\"{st.session_state.get('search_query_text', '')}\"*")
        cols = st.columns(len(search_matches))
        for idx, match in enumerate(search_matches):
            with cols[idx]:
                img_p = match.get("image_path")
                if img_p and Path(img_p).exists():
                    st.image(img_p, use_container_width=True)
                ts = int(round(match.get("timestamp", 0)))
                time_disp = match.get("start_time", format_timestamp(ts))
                st.markdown(f"**⏱ {time_disp}**")
                st.caption(f"Similarity: {match.get('similarity_pct', 'N/A')} (Score: {match.get('score', 0):.3f})")
                if match.get("labels"):
                    st.caption(f"Objects: {', '.join(match['labels'])}")
                if st.button(f"▶ Jump to {time_disp}", key=f"jump_{idx}", use_container_width=True):
                    st.session_state["video_seek_time"] = ts
                    st.rerun()
    elif st.session_state.get("search_query_text"):
        st.info("No matching keyframes found for your query.")

    # Optional Event Analysis & Raw Code Sections (Shown on press)
    st.markdown("<div class='section-label'>05 / Deep-dive inspection</div><h2 class='section-title'>Event analysis & evidence code</h2>", unsafe_allow_html=True)
    st.caption("Event analysis and raw structured data are optional. Press an option below to reveal details.")

    with st.expander("📊 Show Event Analysis (Activity Summary & Timeline)", expanded=False):
        st.markdown("<div class='section-label'>Machine brief</div><h4 style='color:#f1f5ff;margin-top:0;'>Activity summary</h4>", unsafe_allow_html=True)
        st.write(build_summary(result["events"]))
        st.markdown("<div class='section-label'>Timeline</div><h4 style='color:#f1f5ff;margin-top:0;'>Chronological event ledger</h4>", unsafe_allow_html=True)
        if result["events"]:
            for e in result["events"]:
                st.markdown(f"<div class='event-row'><span class='event-time'>{e['start_time']}</span><span class='event-type'>{e['event_type'].replace('_', ' ').title()}</span><span class='event-meta'>{e['roi'].replace('_', ' ')} · ID {e['event_id']}</span></div>", unsafe_allow_html=True)
        else:
            st.info("No configured events were generated for this video.")

    with st.expander("💻 Show Raw Event Code (JSON)", expanded=False):
        if result["events"]:
            st.code(json.dumps(result["events"], indent=2), language="json")
        else:
            st.info("No event records available.")

    st.markdown("<div class='section-label'>06 / Export package</div><h2 class='section-title'>Take the evidence with you</h2>", unsafe_allow_html=True)
    downloads = st.columns(3)
    for column, (label, key, mime) in zip(downloads, [("↓ Event data · JSON", "json", "application/json"), ("↓ Event data · CSV", "csv", "text/csv"), ("↓ Annotated video · MP4", "video", "video/mp4")]):
        with column:
            st.download_button(label, data=result[key].read_bytes(), file_name=result[key].name, mime=mime, use_container_width=True)
else:
    st.caption("Upload a clip, tune the analysis controls, and begin when you are ready.")
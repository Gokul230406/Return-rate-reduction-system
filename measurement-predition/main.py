"""
main.py — 3D Body Measurement System
=====================================
Hackathon prototype — Real-time clothing measurement via webcam.

DEMO FLOW:
  1. User opens app, enters their height
  2. System detects full body via MediaPipe Pose
  3. Measurements are calculated live and smoothed over 10 frames
  4. 3D skeleton updates in real-time
  5. User exports measurements as JSON

RUN:
  streamlit run main.py

REQUIREMENTS:
  pip install -r requirements.txt
"""

import streamlit as st
import cv2
import numpy as np
import json
import time
import platform
from datetime import datetime
from pathlib import Path

# ── Page config (must be first Streamlit call) ────────────────────────────
st.set_page_config(
    page_title="3D Body Measurement",
    page_icon="🧍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Internal modules ──────────────────────────────────────────────────────
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.pose import PoseDetector
from src.measurement  import MeasurementEngine
from src.calibration  import CalibrationEngine, draw_calibration_overlay
from src.database     import DatabaseManager


# ────────────────────────────────────────────────────────────────────────────
# CSS — dark cyberpunk theme
# ────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Rajdhani:wght@300;500;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Rajdhani', sans-serif;
    background: #0D1117;
    color: #E6EDF3;
}
h1, h2, h3 { font-family: 'Space Mono', monospace; }

.metric-card {
    background: #161B22;
    border: 1px solid #21262D;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute; top: 0; left: 0;
    width: 3px; height: 100%;
    background: #00FF96;
}
.metric-label {
    font-size: 11px; color: #8B949E;
    text-transform: uppercase; letter-spacing: 1px;
}
.metric-value {
    font-family: 'Space Mono', monospace;
    font-size: 22px; color: #00FF96;
    font-weight: 700;
}
.metric-unit { font-size: 12px; color: #8B949E; }

.accuracy-bar {
    background: #161B22;
    border-radius: 4px;
    height: 8px;
    overflow: hidden;
}
.accuracy-fill {
    height: 100%;
    border-radius: 4px;
    background: linear-gradient(90deg, #00FF96, #00BFFF);
    transition: width 0.5s ease;
}

.size-badge {
    display: inline-block;
    background: linear-gradient(135deg, #00FF96, #00BFFF);
    color: #0D1117;
    font-family: 'Space Mono', monospace;
    font-weight: 700;
    font-size: 28px;
    padding: 8px 24px;
    border-radius: 6px;
    margin-top: 4px;
}

.status-ok  { color: #00FF96; }
.status-bad { color: #FF6B6B; }

.section-title {
    font-family: 'Space Mono', monospace;
    font-size: 13px;
    color: #8B949E;
    text-transform: uppercase;
    letter-spacing: 2px;
    border-bottom: 1px solid #21262D;
    padding-bottom: 6px;
    margin-bottom: 12px;
}
</style>
""", unsafe_allow_html=True)


# ────────────────────────────────────────────────────────────────────────────
# Session state initialisation
# ────────────────────────────────────────────────────────────────────────────
if "running" not in st.session_state:
    st.session_state.running          = False
if "last_measurements" not in st.session_state:
    st.session_state.last_measurements = None
if "frame_count" not in st.session_state:
    st.session_state.frame_count      = 0
if "last_height_cm" not in st.session_state:
    st.session_state.last_height_cm = None


# ────────────────────────────────────────────────────────────────────────────
# Sidebar — settings & calibration
# ────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🧍 BodyScan 3D")
    st.markdown("*Real-time body measurement*")
    st.divider()

    st.markdown('<div class="section-title">Calibration</div>', unsafe_allow_html=True)
    user_height = st.number_input(
        "Your Height (cm) — REQUIRED",
        min_value=120.0, max_value=220.0, value=170.0, step=1.0,
        help="Enter your actual height. This is used to convert pixels → cm."
    )

    camera_index = st.selectbox("Camera", options=[0, 1, 2], index=0)

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        start_btn = st.button("▶ START", use_container_width=True, type="primary")
    with col2:
        stop_btn  = st.button("⏹ STOP",  use_container_width=True)

    if start_btn:
        st.session_state.running = True
    if stop_btn:
        st.session_state.running = False

    st.divider()
    st.markdown('<div class="section-title">Instructions</div>', unsafe_allow_html=True)
    st.markdown("""
1. Enter your height above  
2. Stand **1.5–2 m** from camera  
3. Ensure **full body visible**  
4. Keep arms slightly away from body  
5. Stand still for best accuracy  
""")

    # Export
    st.divider()
    st.markdown('<div class="section-title">Export</div>', unsafe_allow_html=True)
    if st.session_state.last_measurements:
        export_data = {
            "timestamp": datetime.now().isoformat(),
            "measurements_cm": st.session_state.last_measurements.to_dict(),
            "size_suggestion": st.session_state.last_measurements.size_suggestion,
        }
        st.download_button(
            label="💾 Export JSON",
            data=json.dumps(export_data, indent=2),
            file_name=f"body_measurements_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True,
        )
    else:
        st.button("💾 Export JSON", disabled=True, use_container_width=True)


# ────────────────────────────────────────────────────────────────────────────
# Main layout
# ────────────────────────────────────────────────────────────────────────────
st.markdown("# 🧍 BodyScan 3D — Real-Time Measurement System")


col_feed = st.container()

with col_feed:
    st.markdown('<div class="section-title">Live Feed</div>', unsafe_allow_html=True)
    feed_placeholder = st.empty()

# ────────────────────────────────────────────────────────────────────────────
# Main loop
# ────────────────────────────────────────────────────────────────────────────
def run_capture_loop():
    pose_detector  = PoseDetector(model_complexity=0)
    meas_engine    = MeasurementEngine(user_height_cm=user_height)
    calib_engine   = CalibrationEngine()
    calib_engine.set_height(user_height)
    
    db_manager = DatabaseManager()
    db_manager.connect()

    # Try default backend first, then Windows DirectShow fallback.
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened() and platform.system() == "Windows":
        cap.release()
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  960)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

    if not cap.isOpened():
        st.error(
            f"Cannot open camera {camera_index}. "
            "Close apps using camera (Zoom/Teams/Camera), then retry or change index."
        )
        return

    fps_history = []
    try:
        while st.session_state.running:
            t0  = time.time()
            ret, frame = cap.read()
            if not ret:
                st.warning("Camera read failed.")
                break

            frame = cv2.flip(frame, 1)   # mirror

            # ── Pose detection ────────────────────────────────────────────
            annotated, landmarks = pose_detector.process_frame(frame)

            st.session_state.frame_count += 1

            # ── Measurements ──────────────────────────────────────────────
            meas = None
            if landmarks:
                if st.session_state.last_height_cm != user_height:
                    meas_engine.update_height(user_height)
                    st.session_state.last_height_cm = user_height
                meas = meas_engine.compute(landmarks, frame.shape)
                if meas:
                    st.session_state.last_measurements = meas

            # ── Calibration state ─────────────────────────────────────────
            pixel_h = meas.pixel_height if meas else 0
            calib_state = calib_engine.update(landmarks, frame, pixel_h)
            
            # ── Auto-stop when accuracy >= 95% ──────────
            if calib_state.estimated_accuracy >= 95.0 and st.session_state.last_measurements:
                st.success("Measurement complete! Target accuracy reached.")
                
                # Save to database
                db_success = db_manager.save_measurement(
                    measurement_data=st.session_state.last_measurements.to_dict(),
                    size_suggestion=st.session_state.last_measurements.size_suggestion
                )
                
                if db_success:
                    st.success("Measurements automatically saved to MongoDB!")
                else:
                    st.error("Could not save to MongoDB. Check terminal logs.")
                
                st.session_state.running = False
                time.sleep(2) # Delay to let user see the success messages
                st.rerun()

            # ── Overlays on webcam frame ──────────────────────────────────
            annotated = draw_calibration_overlay(annotated, calib_state)

            # FPS counter
            dt = time.time() - t0
            fps_history.append(1.0 / dt if dt > 0 else 0)
            if len(fps_history) > 20:
                fps_history.pop(0)
            fps = sum(fps_history) / len(fps_history)
            cv2.putText(
                annotated, f"FPS: {fps:.0f}",
                (10, annotated.shape[0] - 38),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1,
            )

            # ── Display webcam feed ───────────────────────────────────────
            rgb_frame = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            feed_placeholder.image(rgb_frame, channels="RGB", use_container_width=True)

    finally:
        cap.release()
        pose_detector.release()


# ────────────────────────────────────────────────────────────────────────────
# Static preview when not running
# ────────────────────────────────────────────────────────────────────────────
if not st.session_state.running:
    with col_feed:
        feed_placeholder.markdown("""
        <div style='
            background:#161B22;
            border:1px dashed #21262D;
            border-radius:8px;
            height:380px;
            display:flex;
            flex-direction:column;
            align-items:center;
            justify-content:center;
            color:#555;
            font-family:Space Mono,monospace;
        '>
            <div style='font-size:48px;margin-bottom:16px;'>📷</div>
            <div style='font-size:14px;'>Press ▶ START to begin</div>
            <div style='font-size:11px;margin-top:8px;color:#333;'>
                Stand 1.5–2 m from camera, full body visible
            </div>
        </div>
        """, unsafe_allow_html=True)

else:
    run_capture_loop()

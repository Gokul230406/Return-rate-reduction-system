"""
calibration.py — Calibration utilities and accuracy estimation.

CALIBRATION STRATEGY:
  Primary:   User enters their known height → scale factor computed each frame.
  Secondary: (Optional) Detect A4 paper in frame → pixel/cm ratio from paper size.
  Output:    "Estimated Accuracy: XX%" displayed in UI.

ACCURACY MODEL:
  Base accuracy starts at 70% (uncalibrated pose only).
  +10% for height-calibrated measurement.
  +5%  for stable, non-moving pose (low landmark jitter).
  +5%  for good lighting (high average landmark visibility).
  +5%  for optimal distance (person fills 40–80% of frame height).
  Max displayed accuracy: 100%.
"""

import cv2
import numpy as np
from dataclasses import dataclass
from typing import Optional, Dict, Tuple
from src.pose import Landmark, VISIBILITY_THRESHOLD


# A4 paper physical dimensions (mm → cm)
A4_WIDTH_CM  = 21.0
A4_HEIGHT_CM = 29.7


@dataclass
class CalibrationState:
    is_height_set:     bool  = False
    user_height_cm:    float = 170.0
    estimated_accuracy: float = 0.0     # 0–100%
    status_message:    str   = "Enter your height to begin calibration."
    pose_stable:       bool  = False
    distance_ok:       bool  = False
    visibility_ok:     bool  = False
    a4_detected:       bool  = False
    a4_scale_cm_px:    float = 0.0


class CalibrationEngine:
    """
    Tracks calibration quality and computes estimated measurement accuracy.
    """

    def __init__(self):
        self.state = CalibrationState()
        self._prev_landmarks: Optional[Dict[str, Landmark]] = None
        self._jitter_history = []   # rolling variance
        self._JITTER_WINDOW  = 15

    def set_height(self, height_cm: float):
        self.state.user_height_cm  = height_cm
        self.state.is_height_set   = True
        self.state.status_message  = f"Height set to {height_cm:.0f} cm ✓"

    def update(
        self,
        landmarks: Optional[Dict[str, Landmark]],
        frame: np.ndarray,
        pixel_height: float = 0,
    ) -> CalibrationState:
        """
        Call every frame. Updates accuracy estimate and status.
        """
        s = self.state
        if landmarks is None:
            s.estimated_accuracy = 0.0
            s.status_message     = "No body detected."
            s.pose_stable        = False
            return s

        # ── Visibility check ─────────────────────────────────────────────
        vis_values = [
            lm.visibility for lm in landmarks.values()
            if lm.visibility > 0
        ]
        avg_vis = sum(vis_values) / len(vis_values) if vis_values else 0
        s.visibility_ok = avg_vis >= 0.80

        # ── Distance / frame coverage check ─────────────────────────────
        if pixel_height > 0:
            frame_h = frame.shape[0]
            ratio   = pixel_height / frame_h
            s.distance_ok = 0.40 <= ratio <= 0.85
        else:
            s.distance_ok = False

        # ── Pose stability (low inter-frame jitter) ──────────────────────
        jitter = 0.0
        if self._prev_landmarks:
            diffs = []
            for name, lm in landmarks.items():
                if name in self._prev_landmarks:
                    pl = self._prev_landmarks[name]
                    d  = ((lm.px - pl.px)**2 + (lm.py - pl.py)**2) ** 0.5
                    diffs.append(d)
            jitter = sum(diffs) / len(diffs) if diffs else 0.0

        self._jitter_history.append(jitter)
        if len(self._jitter_history) > self._JITTER_WINDOW:
            self._jitter_history.pop(0)
        avg_jitter  = sum(self._jitter_history) / len(self._jitter_history)
        s.pose_stable = avg_jitter < 5.0    # < 5 px avg movement → stable

        self._prev_landmarks = landmarks

        # ── Optional A4 detection ─────────────────────────────────────────
        a4_result = self._detect_a4(frame)
        if a4_result:
            s.a4_detected, s.a4_scale_cm_px = a4_result

        # ── Accuracy score ───────────────────────────────────────────────
        score = 60.0
        if s.is_height_set:  score += 15.0
        if s.visibility_ok:  score += 7.0
        if s.distance_ok:    score += 7.0
        if s.pose_stable:    score += 6.0
        if s.a4_detected:    score += 5.0
        s.estimated_accuracy = min(100.0, score)

        # ── Human-readable status ────────────────────────────────────────
        tips = []
        if not s.is_height_set:
            tips.append("Enter your height")
        if not s.distance_ok:
            tips.append("Move so body fills 40–80% of frame")
        if not s.visibility_ok:
            tips.append("Improve lighting or remove occlusions")
        if not s.pose_stable:
            tips.append("Stand still")

        s.status_message = " | ".join(tips) if tips else "Calibration optimal ✓"
        return s

    # ── A4 Sheet Detection ───────────────────────────────────────────────
    def _detect_a4(
        self, frame: np.ndarray
    ) -> Optional[Tuple[bool, float]]:
        """
        Detect a white A4 sheet and compute px/cm scale.
        Returns (True, cm_per_px) or None.
        """
        try:
            gray     = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blurred  = cv2.GaussianBlur(gray, (5, 5), 0)
            edges    = cv2.Canny(blurred, 50, 150)
            contours, _ = cv2.findContours(
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )

            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area < 5000:   # too small
                    continue
                peri   = cv2.arcLength(cnt, True)
                approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)

                if len(approx) == 4:  # quadrilateral
                    # Check aspect ratio ~ A4 (1.41)
                    x, y, w, h = cv2.boundingRect(approx)
                    ratio = max(w, h) / (min(w, h) + 1e-5)
                    if 1.30 < ratio < 1.55:
                        # Assume long side = 29.7 cm
                        px_long = max(w, h)
                        cm_per_px = A4_HEIGHT_CM / px_long
                        return True, cm_per_px
        except Exception:
            pass
        return None


# ──────────────────────────────────────────
# Overlay helpers (drawn on the webcam feed)
# ──────────────────────────────────────────
def draw_calibration_overlay(
    frame: np.ndarray,
    state: CalibrationState,
) -> np.ndarray:
    """Draw calibration status and accuracy bar onto frame."""
    h, w = frame.shape[:2]

    # Accuracy bar background
    bar_x, bar_y, bar_w, bar_h = w - 220, 10, 200, 25
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (40, 40, 40), -1)

    # Filled portion
    pct   = state.estimated_accuracy / 100.0
    color = (0, 200, 80) if pct >= 0.80 else (0, 165, 255) if pct >= 0.60 else (0, 60, 200)
    cv2.rectangle(
        frame,
        (bar_x, bar_y),
        (bar_x + int(bar_w * pct), bar_y + bar_h),
        color, -1
    )
    cv2.putText(
        frame,
        f"Accuracy: {state.estimated_accuracy:.0f}%",
        (bar_x + 4, bar_y + 18),
        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1
    )

    # Status tip at bottom
    cv2.putText(
        frame, state.status_message,
        (10, h - 15),
        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1
    )

    # Checklist
    checks = [
        ("Height set",   state.is_height_set),
        ("Good distance",state.distance_ok),
        ("Good lighting",state.visibility_ok),
        ("Stable pose",  state.pose_stable),
    ]
    for i, (label, ok) in enumerate(checks):
        color  = (0, 220, 80) if ok else (60, 60, 200)
        symbol = "✓" if ok else "○"
        cv2.putText(
            frame, f"{symbol} {label}",
            (10, 30 + i * 22),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52, color, 1
        )

    return frame

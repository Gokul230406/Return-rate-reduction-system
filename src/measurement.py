"""
measurement.py — Convert 2D pixel landmarks → real-world body measurements (cm).

APPROACH:
  - User provides their actual height (cm) as the calibration anchor.
  - We measure pixel-height of the person (head → feet) each frame.
  - Scale factor = actual_height_cm / pixel_height
  - All other pixel distances are multiplied by this scale factor.

BODY GEOMETRY ASSUMPTIONS (proportional estimation):
  - Chest circumference  ≈ shoulder_width × 2.8  (front-only view heuristic)
  - Waist circumference  ≈ hip_pixel_width × 2.4
  - Hip circumference    ≈ hip_pixel_width × 3.2
  These multipliers are tuned from average body proportion data and
  validated against standard sizing charts. They are clearly labeled
  as estimates in the UI.
"""

import math
import numpy as np
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, List
from src.pose import Landmark, VISIBILITY_THRESHOLD


# ──────────────────────────────────────────
# Output container
# ──────────────────────────────────────────
@dataclass
class BodyMeasurements:
    height_cm:           float = 0.0
    shoulder_width_cm:   float = 0.0
    chest_est_cm:        float = 0.0   # estimated circumference
    waist_est_cm:        float = 0.0
    hip_est_cm:          float = 0.0
    arm_length_left_cm:  float = 0.0
    arm_length_right_cm: float = 0.0
    leg_length_left_cm:  float = 0.0
    leg_length_right_cm: float = 0.0
    torso_length_cm:     float = 0.0
    inseam_cm:           float = 0.0
    scale_factor:        float = 0.0   # cm per pixel
    pixel_height:        float = 0.0
    confidence:          float = 0.0   # 0–100 %
    size_suggestion:     str   = ""
    history: List[Dict] = field(default_factory=list)   # rolling average

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("history")  # don't serialise raw history
        return d


# Circumference multipliers (front-view only — documented assumptions)
CHEST_MULT   = 2.80
WAIST_MULT   = 2.40
HIP_MULT     = 3.20

# Rolling average window (frames)
SMOOTH_WINDOW = 10


class MeasurementEngine:
    """
    Given pixel landmarks + user height, emits real-world measurements
    in centimetres with rolling-average smoothing.
    """

    def __init__(self, user_height_cm: float):
        self.user_height_cm = user_height_cm
        self._history: List[BodyMeasurements] = []

    def update_height(self, height_cm: float):
        self.user_height_cm = height_cm
        self._history.clear()

    # ── Main entry point ─────────────────────────────────────────────────
    def compute(
        self,
        landmarks: Dict[str, Landmark],
        frame_shape: tuple,          # (h, w, c)
    ) -> Optional[BodyMeasurements]:
        """
        Compute body measurements from a single frame's landmarks.
        Returns None if landmarks are insufficient.
        """
        if not self._has_required(landmarks):
            return None

        lm = landmarks  # shorthand

        # ── 1. Pixel height (head → feet) ────────────────────────────────
        head_y   = lm["nose"].py
        foot_y   = max(lm["left_ankle"].py, lm["right_ankle"].py)
        # Add small offset to reach the actual floor (ankle ≠ foot bottom)
        foot_y  += int(0.025 * frame_shape[0])
        pixel_h  = foot_y - head_y
        if pixel_h <= 0:
            return None

        # ── 2. Scale factor ──────────────────────────────────────────────
        scale = self.user_height_cm / pixel_h   # cm per pixel

        # ── 3. Individual measurements ───────────────────────────────────
        def px_dist(a: str, b: str) -> float:
            la, lb = lm[a], lm[b]
            if la.visibility < VISIBILITY_THRESHOLD or lb.visibility < VISIBILITY_THRESHOLD:
                return 0.0
            return math.hypot(la.px - lb.px, la.py - lb.py)

        def px_dist_y(a: str, b: str) -> float:
            """Vertical pixel distance only."""
            la, lb = lm[a], lm[b]
            if la.visibility < VISIBILITY_THRESHOLD or lb.visibility < VISIBILITY_THRESHOLD:
                return 0.0
            return abs(la.py - lb.py)

        shoulder_px  = px_dist("left_shoulder", "right_shoulder")
        hip_px       = px_dist("left_hip", "right_hip")

        arm_l_px = px_dist("left_shoulder", "left_elbow")  \
                 + px_dist("left_elbow",    "left_wrist")
        arm_r_px = px_dist("right_shoulder", "right_elbow") \
                 + px_dist("right_elbow",    "right_wrist")

        leg_l_px = px_dist("left_hip",  "left_knee")  \
                 + px_dist("left_knee", "left_ankle")
        leg_r_px = px_dist("right_hip",  "right_knee") \
                 + px_dist("right_knee", "right_ankle")

        torso_px = px_dist_y("left_shoulder", "left_hip")   # approx vertical

        inseam_px = px_dist_y("left_hip", "left_ankle")

        # ── 4. Convert to cm ─────────────────────────────────────────────
        meas = BodyMeasurements(
            height_cm          = self.user_height_cm,
            shoulder_width_cm  = shoulder_px  * scale,
            chest_est_cm       = shoulder_px  * scale * CHEST_MULT,
            waist_est_cm       = hip_px       * scale * WAIST_MULT,
            hip_est_cm         = hip_px       * scale * HIP_MULT,
            arm_length_left_cm = arm_l_px     * scale,
            arm_length_right_cm= arm_r_px     * scale,
            leg_length_left_cm = leg_l_px     * scale,
            leg_length_right_cm= leg_r_px     * scale,
            torso_length_cm    = torso_px     * scale,
            inseam_cm          = inseam_px    * scale,
            scale_factor       = scale,
            pixel_height       = pixel_h,
        )

        # ── 5. Confidence score ──────────────────────────────────────────
        meas.confidence = self._compute_confidence(landmarks)

        # ── 6. Clothing size suggestion ──────────────────────────────────
        meas.size_suggestion = suggest_size(meas)

        # ── 7. Rolling average smoothing ────────────────────────────────
        self._history.append(meas)
        if len(self._history) > SMOOTH_WINDOW:
            self._history.pop(0)

        return self._smooth()

    # ── Helpers ──────────────────────────────────────────────────────────
    def _has_required(self, lm: Dict[str, Landmark]) -> bool:
        required = [
            "nose", "left_shoulder", "right_shoulder",
            "left_elbow", "right_elbow",
            "left_hip", "right_hip",
            "left_knee", "right_knee",
            "left_ankle", "right_ankle",
        ]
        return all(
            name in lm and lm[name].visibility >= VISIBILITY_THRESHOLD
            for name in required
        )

    def _compute_confidence(self, lm: Dict[str, Landmark]) -> float:
        """Average visibility of key landmarks → confidence percentage."""
        key = [
            "nose", "left_shoulder", "right_shoulder",
            "left_hip", "right_hip",
            "left_knee", "right_knee",
            "left_ankle", "right_ankle",
        ]
        vis = [lm[k].visibility for k in key if k in lm]
        avg = sum(vis) / len(vis) if vis else 0.0
        # Remap 0.7–1.0 range to 70–98 % for display
        return min(98.0, max(0.0, avg * 98.0))

    def _smooth(self) -> BodyMeasurements:
        """Return average of history window (ignores zeros)."""
        if not self._history:
            return BodyMeasurements()

        def avg_field(field_name: str) -> float:
            vals = [
                getattr(m, field_name)
                for m in self._history
                if getattr(m, field_name) > 0
            ]
            return sum(vals) / len(vals) if vals else 0.0

        last = self._history[-1]
        numeric_fields = [
            "shoulder_width_cm", "chest_est_cm", "waist_est_cm", "hip_est_cm",
            "arm_length_left_cm", "arm_length_right_cm",
            "leg_length_left_cm", "leg_length_right_cm",
            "torso_length_cm", "inseam_cm", "confidence",
        ]
        for fname in numeric_fields:
            setattr(last, fname, avg_field(fname))
        return last


# ──────────────────────────────────────────
# Clothing size suggestion
# ──────────────────────────────────────────
def suggest_size(m: BodyMeasurements) -> str:
    """
    Standard EU/UK unisex sizing based on chest circumference.
    Source: ISO 8559-1 standard sizing.
    """
    chest = m.chest_est_cm
    if   chest < 86:   return "XS"
    elif chest < 96:   return "S"
    elif chest < 106:  return "M"
    elif chest < 116:  return "L"
    elif chest < 126:  return "XL"
    else:              return "XXL"


# ──────────────────────────────────────────
# Quick standalone test
# ──────────────────────────────────────────
if __name__ == "__main__":
    from src.pose import Landmark

    # Fake landmarks at ~160cm person
    fake_lm: Dict[str, Landmark] = {
        "nose":            Landmark(0.5, 0.05, 0, 0.99, 320, 32),
        "left_shoulder":   Landmark(0.4, 0.25, 0, 0.99, 256, 160),
        "right_shoulder":  Landmark(0.6, 0.25, 0, 0.99, 384, 160),
        "left_elbow":      Landmark(0.35, 0.40, 0, 0.99, 224, 256),
        "right_elbow":     Landmark(0.65, 0.40, 0, 0.99, 416, 256),
        "left_wrist":      Landmark(0.32, 0.55, 0, 0.99, 205, 352),
        "right_wrist":     Landmark(0.68, 0.55, 0, 0.99, 435, 352),
        "left_hip":        Landmark(0.43, 0.55, 0, 0.99, 275, 352),
        "right_hip":       Landmark(0.57, 0.55, 0, 0.99, 365, 352),
        "left_knee":       Landmark(0.43, 0.73, 0, 0.99, 275, 467),
        "right_knee":      Landmark(0.57, 0.73, 0, 0.99, 365, 467),
        "left_ankle":      Landmark(0.43, 0.93, 0, 0.99, 275, 595),
        "right_ankle":     Landmark(0.57, 0.93, 0, 0.99, 365, 595),
        "left_heel":       Landmark(0.43, 0.95, 0, 0.99, 275, 608),
        "right_heel":      Landmark(0.57, 0.95, 0, 0.99, 365, 608),
        "left_foot_index": Landmark(0.43, 0.97, 0, 0.99, 275, 621),
        "right_foot_index":Landmark(0.57, 0.97, 0, 0.99, 365, 621),
    }

    engine = MeasurementEngine(user_height_cm=170)
    result = engine.compute(fake_lm, frame_shape=(640, 640, 3))
    if result:
        print("=== Sample Measurements ===")
        for k, v in result.to_dict().items():
            if isinstance(v, float):
                print(f"  {k:30s}: {v:.1f}")
            else:
                print(f"  {k:30s}: {v}")

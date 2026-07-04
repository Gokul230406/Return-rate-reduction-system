"""
pose.py — Real-time body landmark detection using MediaPipe Pose.

DEMO FLOW:
  1. Captures frames from webcam via OpenCV
  2. Runs MediaPipe Pose to detect 33 body landmarks
  3. Returns normalized + pixel landmark coordinates for downstream use
"""

import cv2
import mediapipe as mp
import numpy as np
from dataclasses import dataclass
from typing import Optional, Dict, Tuple
import sys


# ──────────────────────────────────────────
# Data structure for a single landmark
# ──────────────────────────────────────────
@dataclass
class Landmark:
    x: float          # normalized [0,1]
    y: float          # normalized [0,1]
    z: float          # depth (relative, normalized)
    visibility: float # confidence [0,1]
    px: int = 0       # pixel x
    py: int = 0       # pixel y


# MediaPipe landmark indices we care about
LANDMARK_IDS = {
    "nose":           0,
    "left_shoulder":  11,
    "right_shoulder": 12,
    "left_elbow":     13,
    "right_elbow":    14,
    "left_wrist":     15,
    "right_wrist":    16,
    "left_hip":       23,
    "right_hip":      24,
    "left_knee":      25,
    "right_knee":     26,
    "left_ankle":     27,
    "right_ankle":    28,
    "left_heel":      29,
    "right_heel":     30,
    "left_foot_index":  31,
    "right_foot_index": 32,
}

# Visibility threshold — landmarks below this are ignored
VISIBILITY_THRESHOLD = 0.5


class PoseDetector:
    """
    Wraps MediaPipe Pose for real-time landmark extraction.
    Designed for single-person, full-body, front-facing setup.
    """

    def __init__(
        self,
        model_complexity: int = 1,       # 0=lite, 1=full, 2=heavy
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.5,
    ):
        if not hasattr(mp, "solutions"):
            py_ver = f"{sys.version_info.major}.{sys.version_info.minor}"
            raise RuntimeError(
                "Installed MediaPipe package does not expose 'mp.solutions' "
                f"(Python {py_ver}, mediapipe {getattr(mp, '__version__', 'unknown')}). "
                "This app currently depends on the legacy MediaPipe Solutions API. "
                "Use Python 3.10/3.11 and reinstall dependencies in a fresh venv."
            )
        self.mp_pose = mp.solutions.pose
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.pose = self.mp_pose.Pose(
            model_complexity=model_complexity,
            enable_segmentation=False,
            smooth_landmarks=True,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

        self.last_landmarks: Optional[Dict[str, Landmark]] = None
        self.detection_status: str = "Waiting for body..."

    def process_frame(
        self, frame: np.ndarray
    ) -> Tuple[np.ndarray, Optional[Dict[str, Landmark]]]:
        """
        Process a single BGR frame.
        Returns:
            annotated_frame — frame with skeleton overlay drawn
            landmarks      — dict of name→Landmark, or None if not detected
        """
        h, w = frame.shape[:2]

        # MediaPipe expects RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True

        annotated = frame.copy()

        if results.pose_landmarks:
            self.detection_status = "Body detected ✓"
            # Draw skeleton
            self.mp_draw.draw_landmarks(
                annotated,
                results.pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_draw.DrawingSpec(
                    color=(0, 255, 150), thickness=2, circle_radius=4
                ),
                connection_drawing_spec=self.mp_draw.DrawingSpec(
                    color=(255, 255, 255), thickness=2
                ),
            )

            # Extract landmarks we care about
            lms_raw = results.pose_landmarks.landmark
            landmarks: Dict[str, Landmark] = {}
            for name, idx in LANDMARK_IDS.items():
                lm = lms_raw[idx]
                landmarks[name] = Landmark(
                    x=lm.x,
                    y=lm.y,
                    z=lm.z,
                    visibility=lm.visibility,
                    px=int(lm.x * w),
                    py=int(lm.y * h),
                )

            self.last_landmarks = landmarks
            return annotated, landmarks

        else:
            self.detection_status = "No body detected — ensure full body is visible"
            self.last_landmarks = None
            return annotated, None

    def check_full_body_visible(
        self, landmarks: Dict[str, Landmark]
    ) -> Tuple[bool, str]:
        """
        Verify that key landmarks are visible enough for measurement.
        Returns (ok, message).
        """
        required = [
            "nose", "left_shoulder", "right_shoulder",
            "left_hip", "right_hip",
            "left_ankle", "right_ankle",
        ]
        missing = []
        for name in required:
            lm = landmarks.get(name)
            if lm is None or lm.visibility < VISIBILITY_THRESHOLD:
                missing.append(name)

        if missing:
            return False, f"Move back — can't see: {', '.join(missing)}"
        return True, "Full body visible ✓"

    def get_world_landmarks(self, frame: np.ndarray) -> Optional[object]:
        """Return raw MediaPipe world landmarks (metric scale) for 3D viz."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        if results.pose_world_landmarks:
            return results.pose_world_landmarks
        return None

    def release(self):
        self.pose.close()


# ──────────────────────────────────────────
# Standalone test
# ──────────────────────────────────────────
if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    detector = PoseDetector()

    print("Press Q to quit")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)
        annotated, lms = detector.process_frame(frame)
        cv2.putText(
            annotated, detector.detection_status, (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
        )
        cv2.imshow("Pose Test", annotated)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    detector.release()
    cv2.destroyAllWindows()

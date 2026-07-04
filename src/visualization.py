"""
visualization.py — Real-time 3D skeleton + measurement display.

APPROACH:
  Uses Matplotlib (Agg backend) so it works headlessly inside Streamlit.
  Renders a 3D stick-figure from MediaPipe world landmarks.
  Returns the figure as a NumPy image (RGB) that Streamlit can display.

  The 3D plot updates every frame to animate the skeleton live.

  Also provides a 2D measurement chart rendered as an image.
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")   # non-interactive, works in Streamlit
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D          # noqa: F401 — registers 3D projection
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from typing import Optional, Dict, List
from src.measurement import BodyMeasurements


# ── Skeleton connections (MediaPipe 33-landmark indices) ─────────────────
SKELETON_CONNECTIONS = [
    # Spine / torso
    (11, 12),   # shoulders
    (11, 23),   # left shoulder → left hip
    (12, 24),   # right shoulder → right hip
    (23, 24),   # hips

    # Left arm
    (11, 13), (13, 15),

    # Right arm
    (12, 14), (14, 16),

    # Left leg
    (23, 25), (25, 27), (27, 29), (29, 31),

    # Right leg
    (24, 26), (26, 28), (28, 30), (30, 32),

    # Head
    (0, 11), (0, 12),
]

# Colour segments for visual appeal
SEGMENT_COLOURS = {
    (11, 12): "#00FF96",   # shoulders — green
    (11, 23): "#00BFFF",   # left torso
    (12, 24): "#00BFFF",   # right torso
    (23, 24): "#00BFFF",   # hips
    (11, 13): "#FF6B6B",   # left arm
    (13, 15): "#FF6B6B",
    (12, 14): "#FFA07A",   # right arm
    (14, 16): "#FFA07A",
    (23, 25): "#A8FF78",   # left leg
    (25, 27): "#A8FF78",
    (27, 29): "#A8FF78",
    (29, 31): "#A8FF78",
    (24, 26): "#78FFD6",   # right leg
    (26, 28): "#78FFD6",
    (28, 30): "#78FFD6",
    (30, 32): "#78FFD6",
    (0,  11): "#FFD700",   # head
    (0,  12): "#FFD700",
}


# ────────────────────────────────────────────────────────────────────────
class SkeletonVisualizer:
    """Renders a 3D stick figure and measurement panel as NumPy images."""

    def __init__(self, fig_size=(5, 6), dpi=90):
        self.fig_size = fig_size
        self.dpi      = dpi

    # ── 3D Skeleton ──────────────────────────────────────────────────────
    def render_skeleton(
        self,
        world_landmarks,           # MediaPipe pose_world_landmarks
        azimuth: float = 30,
    ) -> np.ndarray:
        """
        Render the 3D skeleton.
        Returns an (H, W, 3) uint8 RGB image.
        """
        fig = plt.figure(figsize=self.fig_size, dpi=self.dpi)
        ax  = fig.add_subplot(111, projection="3d")

        # Dark background to match UI
        fig.patch.set_facecolor("#0D1117")
        ax.set_facecolor("#0D1117")

        if world_landmarks:
            xs = [lm.x for lm in world_landmarks.landmark]
            ys = [lm.y for lm in world_landmarks.landmark]
            zs = [lm.z for lm in world_landmarks.landmark]

            # Plot joints
            ax.scatter(xs, zs, [-y for y in ys],
                       c="#00FF96", s=20, zorder=5, depthshade=False)

            # Plot bones
            for (i, j) in SKELETON_CONNECTIONS:
                if i >= len(xs) or j >= len(xs):
                    continue
                colour = SEGMENT_COLOURS.get((i, j),
                          SEGMENT_COLOURS.get((j, i), "#FFFFFF"))
                ax.plot(
                    [xs[i], xs[j]],
                    [zs[i], zs[j]],
                    [-ys[i], -ys[j]],
                    c=colour, linewidth=2.5, alpha=0.9,
                )
        else:
            # Placeholder
            ax.text(0, 0, 0, "Detecting…", color="gray",
                    ha="center", va="center", fontsize=12)

        # Styling
        ax.set_xlabel("X", color="#555")
        ax.set_ylabel("Z (depth)", color="#555")
        ax.set_zlabel("Height", color="#555")
        ax.tick_params(colors="#333")
        for pane in [ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane]:
            pane.fill = False
            pane.set_edgecolor("#222")
        ax.grid(True, color="#222", linewidth=0.5)
        ax.set_title("3D Skeleton", color="#00FF96", fontsize=11, pad=8)
        ax.view_init(elev=10, azim=azimuth)

        img = _fig_to_rgb(fig)
        plt.close(fig)
        return img

    # ── Measurement Bar Chart ────────────────────────────────────────────
    def render_measurements(
        self,
        meas: Optional[BodyMeasurements],
    ) -> np.ndarray:
        """
        Horizontal bar chart of body measurements.
        Returns an (H, W, 3) uint8 RGB image.
        """
        fig, ax = plt.subplots(figsize=(5, 5), dpi=self.dpi)
        fig.patch.set_facecolor("#0D1117")
        ax.set_facecolor("#0D1117")

        if meas is None:
            ax.text(0.5, 0.5, "No measurements yet",
                    ha="center", va="center", color="gray",
                    transform=ax.transAxes, fontsize=12)
        else:
            labels = [
                "Shoulder",
                "Chest (est)",
                "Waist (est)",
                "Hip (est)",
                "Arm L",
                "Arm R",
                "Leg L",
                "Torso",
            ]
            values = [
                meas.shoulder_width_cm,
                meas.chest_est_cm,
                meas.waist_est_cm,
                meas.hip_est_cm,
                meas.arm_length_left_cm,
                meas.arm_length_right_cm,
                meas.leg_length_left_cm,
                meas.torso_length_cm,
            ]
            colours = [
                "#00FF96", "#00BFFF", "#FFA07A", "#FF6B6B",
                "#FFD700", "#FFD700", "#A8FF78", "#78FFD6",
            ]

            bars = ax.barh(labels, values, color=colours, height=0.6)

            for bar, val in zip(bars, values):
                ax.text(
                    bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                    f"{val:.1f} cm",
                    va="center", ha="left", color="white", fontsize=8.5,
                )

            ax.set_xlabel("cm", color="#888")
            ax.set_xlim(0, max(values) * 1.25 + 5 if values else 120)
            ax.tick_params(colors="#888")
            ax.set_title("Body Measurements", color="#00FF96",
                         fontsize=11, pad=8)
            for spine in ax.spines.values():
                spine.set_edgecolor("#333")
            ax.xaxis.grid(True, color="#222", linewidth=0.5)

        img = _fig_to_rgb(fig)
        plt.close(fig)
        return img


# ── Utility ──────────────────────────────────────────────────────────────
def _fig_to_rgb(fig: plt.Figure) -> np.ndarray:
    """Convert a Matplotlib figure to an (H, W, 3) uint8 NumPy array."""
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    # Matplotlib >=3.10 removed tostring_rgb on some Agg canvases.
    if hasattr(fig.canvas, "tostring_rgb"):
        buf = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
        return buf.reshape(h, w, 3)

    rgba = np.asarray(fig.canvas.buffer_rgba(), dtype=np.uint8)
    return rgba[:, :, :3].copy()


# ── Draw landmark overlay on webcam frame ───────────────────────────────
def draw_measurements_on_frame(
    frame: np.ndarray,
    meas: Optional[BodyMeasurements],
) -> np.ndarray:
    """
    Overlay key measurements as text directly on the webcam frame.
    Returns annotated frame.
    """
    if meas is None:
        return frame

    overlay = frame.copy()
    # Semi-transparent panel on right side
    h, w = frame.shape[:2]
    panel_w = 210
    cv2_rect(overlay, (w - panel_w - 8, 50), (w - 8, 270), (10, 10, 30), alpha=0.75)

    lines = [
        f"Height:    {meas.height_cm:.0f} cm",
        f"Shoulder:  {meas.shoulder_width_cm:.1f} cm",
        f"Chest~:    {meas.chest_est_cm:.1f} cm",
        f"Waist~:    {meas.waist_est_cm:.1f} cm",
        f"Hip~:      {meas.hip_est_cm:.1f} cm",
        f"Arm L:     {meas.arm_length_left_cm:.1f} cm",
        f"Leg L:     {meas.leg_length_left_cm:.1f} cm",
        f"Size:      {meas.size_suggestion}",
    ]
    import cv2
    for i, line in enumerate(lines):
        cv2.putText(
            overlay, line,
            (w - panel_w, 72 + i * 27),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 150), 1,
        )

    import cv2
    return cv2.addWeighted(overlay, 0.85, frame, 0.15, 0)


def cv2_rect(img, pt1, pt2, colour, alpha=0.5):
    """Draw a filled semi-transparent rectangle on img in-place."""
    import cv2
    sub = img[pt1[1]:pt2[1], pt1[0]:pt2[0]]
    rect = np.full_like(sub, colour[::-1])  # BGR
    cv2.addWeighted(rect, alpha, sub, 1 - alpha, 0, sub)

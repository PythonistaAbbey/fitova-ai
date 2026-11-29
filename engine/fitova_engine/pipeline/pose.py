"""Pose observation data model and a MediaPipe Pose Landmarker adapter.

The rest of the engine depends only on ``PoseObservation``; the detector is
swappable (MediaPipe today, any validated, commercially licensed model later).

MediaPipe Pose landmarks are skeletal keypoints. They are NOT body-surface points
and must never be used directly as circumference endpoints.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# MediaPipe BlazePose 33-landmark topology (index -> name)
LANDMARK_NAMES = [
    "nose", "left_eye_inner", "left_eye", "left_eye_outer", "right_eye_inner", "right_eye", "right_eye_outer",
    "left_ear", "right_ear", "mouth_left", "mouth_right", "left_shoulder", "right_shoulder", "left_elbow",
    "right_elbow", "left_wrist", "right_wrist", "left_pinky", "right_pinky", "left_index", "right_index",
    "left_thumb", "right_thumb", "left_hip", "right_hip", "left_knee", "right_knee", "left_ankle",
    "right_ankle", "left_heel", "right_heel", "left_foot_index", "right_foot_index",
]
IDX = {n: i for i, n in enumerate(LANDMARK_NAMES)}

MODEL_URLS = {
    "lite": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
    "full": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task",
    "heavy": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task",
}


@dataclass
class PoseObservation:
    """One detected person in one frame."""

    image_xyv: np.ndarray  # (33,3) normalised x, y in [0,1] (may fall outside), visibility in [0,1]
    world_xyz: np.ndarray | None = None  # (33,3) metres, hip-centred, model-relative (NOT metric truth)
    mask: np.ndarray | None = None  # (H,W) float in [0,1] person segmentation
    detector: str = "unknown"

    def xy(self, name: str) -> np.ndarray:
        return self.image_xyv[IDX[name], :2]

    def vis(self, name: str) -> float:
        return float(self.image_xyv[IDX[name], 2])


@dataclass
class FramePoses:
    width: int
    height: int
    people: list[PoseObservation]


def yaw_degrees(obs: PoseObservation) -> float | None:
    """Body yaw relative to the camera from world landmarks, in (-180, 180].

    0 = facing the camera, +/-180 = back to camera, +/-90 = side views.
    Uses the hip and shoulder left->right vectors in the x-z plane, and the nose
    to disambiguate front/back. MediaPipe world depth is approximate; output is
    used only to bin frames by viewing angle, never as a measurement.
    """
    if obs.world_xyz is None:
        return None
    w = obs.world_xyz
    v = (w[IDX["right_shoulder"]] - w[IDX["left_shoulder"]]) + (w[IDX["right_hip"]] - w[IDX["left_hip"]])
    # MediaPipe: x to image right, z toward camera is negative. Person facing camera: their right is image left.
    ang = math.degrees(math.atan2(v[2], -v[0]))
    return ((ang + 180.0) % 360.0) - 180.0


def orientation_bin(yaw: float) -> str:
    a = abs(yaw)
    if a <= 22.5:
        return "front"
    if a >= 157.5:
        return "back"
    side = "left" if yaw > 0 else "right"
    if 67.5 <= a <= 112.5:
        return f"side_{side}"
    return f"diagonal_{'front' if a < 90 else 'back'}_{side}"


REQUIRED_BINS = {"front", "back", "side_left", "side_right"}


class MediaPipePoseDetector:
    """Thin adapter around MediaPipe Tasks PoseLandmarker (Apache-2.0 code and model card).

    Model weights are downloaded once into ``FITOVA_MODEL_DIR`` (default ~/.cache/fitova).
    """

    def __init__(self, variant: str = "full", num_poses: int = 3, model_path: str | None = None):
        import mediapipe as mp  # optional dependency
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python import vision

        self._mp = mp
        path = model_path or ensure_model(variant)
        opts = vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=path),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=num_poses,
            output_segmentation_masks=True,
        )
        self._lm = vision.PoseLandmarker.create_from_options(opts)
        self.name = f"mediapipe-pose-landmarker-{variant}"

    def detect(self, bgr: np.ndarray) -> FramePoses:
        rgb = bgr[:, :, ::-1].copy()
        img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        res = self._lm.detect(img)
        people = []
        for i, lms in enumerate(res.pose_landmarks):
            xyv = np.array([[p.x, p.y, p.visibility if p.visibility is not None else 0.0] for p in lms])
            world = None
            if res.pose_world_landmarks:
                world = np.array([[p.x, p.y, p.z] for p in res.pose_world_landmarks[i]])
            mask = None
            if res.segmentation_masks:
                mask = to_2d_mask(res.segmentation_masks[i].numpy_view())
            people.append(PoseObservation(xyv, world, mask, self.name))
        return FramePoses(bgr.shape[1], bgr.shape[0], people)

    def close(self) -> None:
        self._lm.close()


def to_2d_mask(m: np.ndarray) -> np.ndarray:
    """MediaPipe returns (H, W, 1) masks; the engine contract is a 2-D float (H, W) mask."""
    m = np.asarray(m, dtype=np.float32)
    if m.ndim == 3 and m.shape[2] == 1:
        m = m[:, :, 0]
    if m.ndim != 2:
        raise ValueError(f"unexpected mask shape {m.shape}")
    return m


def ensure_model(variant: str) -> str:
    import urllib.request

    d = Path(os.environ.get("FITOVA_MODEL_DIR", Path.home() / ".cache" / "fitova"))
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"pose_landmarker_{variant}.task"
    if not p.exists():
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URLS[variant], tmp)
        tmp.rename(p)
    return str(p)

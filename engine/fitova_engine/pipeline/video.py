"""Stage 1: video decoding and frame selection."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

import cv2
import numpy as np

from ..quality.metrics import FrameMetrics, frame_metrics

MAX_DURATION_S = 90.0
MAX_PIXELS = 3840 * 2160


@dataclass
class VideoInfo:
    fps: float
    frame_count: int
    width: int
    height: int
    duration_s: float
    rotation_deg: int


@dataclass
class Frame:
    index: int
    t_s: float
    image: np.ndarray
    metrics: FrameMetrics | None = None
    dhash: int | None = None
    orientation: str | None = None
    extra: dict = field(default_factory=dict)


def _scan_duration(path: str) -> tuple[int, float]:
    """Decode-pass fallback for files without reliable headers (e.g. browser MediaRecorder WebM)."""
    cap = cv2.VideoCapture(path)
    n, last_ms = 0, 0.0
    try:
        while cap.grab():
            n += 1
            last_ms = max(last_ms, cap.get(cv2.CAP_PROP_POS_MSEC) or 0.0)
            if last_ms > MAX_DURATION_S * 1000 * 1.5:
                break
    finally:
        cap.release()
    return n, last_ms / 1000.0


def probe(path: str) -> VideoInfo:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("unreadable video")
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        rot = int(cap.get(cv2.CAP_PROP_ORIENTATION_META) or 0)
    finally:
        cap.release()
    if w <= 0 or h <= 0:
        raise ValueError("video has no decodable frames")
    if w * h > MAX_PIXELS:
        raise ValueError("video resolution exceeds limit")
    if n <= 0 or not (0 < fps <= 240):
        n, dur = _scan_duration(path)
        if n <= 0:
            raise ValueError("video has no decodable frames")
        fps = n / dur if dur > 0 else 30.0
    dur = n / fps
    if dur > MAX_DURATION_S:
        raise ValueError(f"video longer than {MAX_DURATION_S:.0f}s")
    return VideoInfo(fps, n, w, h, dur, rot)


def sample_frames(path: str, target_fps: float = 4.0) -> Iterator[Frame]:
    """Decode and yield frames at ~``target_fps`` using presentation timestamps (robust to VFR).

    OpenCV applies orientation metadata by default.
    """
    info = probe(path)
    step_ms = 1000.0 / target_fps
    cap = cv2.VideoCapture(path)
    try:
        i, next_ms = 0, 0.0
        while cap.grab():
            t_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            if not t_ms and i > 0:  # no timestamps available: fall back to nominal fps
                t_ms = i * 1000.0 / info.fps
            if t_ms + 1e-6 >= next_ms:
                ok, img = cap.retrieve()
                if ok:
                    yield Frame(i, t_ms / 1000.0, img)
                next_ms += step_ms * max(1, int((t_ms - next_ms) // step_ms) + 1)
            i += 1
    finally:
        cap.release()


def dhash(img: np.ndarray, size: int = 8) -> int:
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    s = cv2.resize(g, (size + 1, size), interpolation=cv2.INTER_AREA)
    bits = (s[:, 1:] > s[:, :-1]).flatten()
    return int(sum(1 << i for i, b in enumerate(bits) if b))


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def drop_redundant(frames: list[Frame], min_hamming: int = 3) -> list[Frame]:
    """Remove consecutive near-duplicates (person not moving between samples)."""
    kept: list[Frame] = []
    for f in frames:
        f.dhash = dhash(f.image) if f.dhash is None else f.dhash
        if not kept or hamming(kept[-1].dhash, f.dhash) >= min_hamming:
            kept.append(f)
    return kept


def annotate_metrics(frames: list[Frame]) -> None:
    for f in frames:
        if f.metrics is None:
            f.metrics = frame_metrics(f.image)


def best_per_orientation(frames: list[Frame], per_bin: int = 3) -> dict[str, list[Frame]]:
    """Pick the sharpest ``per_bin`` frames for each orientation bin (frames need ``orientation``)."""
    out: dict[str, list[Frame]] = {}
    for f in frames:
        if f.orientation is None or f.metrics is None:
            continue
        out.setdefault(f.orientation, []).append(f)
    return {k: sorted(v, key=lambda f: -f.metrics.sharpness)[:per_bin] for k, v in out.items()}

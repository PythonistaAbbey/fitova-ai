"""Per-frame image quality metrics. Pure functions over pixel data."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class FrameMetrics:
    sharpness: float  # variance of Laplacian on a 720p-normalised grayscale image
    mean_luma: float  # 0..255
    dark_fraction: float  # fraction of pixels < 16
    bright_fraction: float  # fraction of pixels > 245
    contrast: float  # std of luma
    person_luma_ratio: float | None  # mean luma inside person mask / outside; None if no mask


def _to_gray_normalised(img: np.ndarray, target_h: int = 720) -> np.ndarray:
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if g.shape[0] != target_h:
        s = target_h / g.shape[0]
        g = cv2.resize(g, (max(1, int(round(g.shape[1] * s))), target_h), interpolation=cv2.INTER_AREA)
    return g


def frame_metrics(img: np.ndarray, person_mask: np.ndarray | None = None) -> FrameMetrics:
    g = _to_gray_normalised(img)
    sharp = float(cv2.Laplacian(g, cv2.CV_64F).var())
    full = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ratio = None
    if person_mask is not None:
        m = person_mask.astype(bool)
        if m.shape != full.shape:
            raise ValueError("mask shape must match image")
        if m.any() and (~m).any():
            ratio = float(full[m].mean() / max(full[~m].mean(), 1e-6))
    return FrameMetrics(
        sharpness=sharp,
        mean_luma=float(full.mean()),
        dark_fraction=float((full < 16).mean()),
        bright_fraction=float((full > 245).mean()),
        contrast=float(full.std()),
        person_luma_ratio=ratio,
    )


def global_shift(prev: np.ndarray, cur: np.ndarray, background_mask: np.ndarray | None = None) -> tuple[float, float]:
    """Estimate the global image translation (px) between frames via phase correlation.

    Used to detect a moving camera in self-rotation capture (camera must be static).
    Person pixels should be excluded with ``background_mask`` (True = background),
    because the rotating person is *supposed* to move.
    """
    # Native resolution: downscaling first costs ~0.5 px of sub-pixel accuracy.
    a = (prev if prev.ndim == 2 else cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)).astype(np.float32)
    b = (cur if cur.ndim == 2 else cv2.cvtColor(cur, cv2.COLOR_BGR2GRAY)).astype(np.float32)
    if background_mask is not None:
        m = background_mask.astype(np.uint8)
        fill_a, fill_b = float(a[m > 0].mean()), float(b[m > 0].mean())
        a = np.where(m > 0, a, fill_a).astype(np.float32)
        b = np.where(m > 0, b, fill_b).astype(np.float32)
    win = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(a, b, win)
    return float(dx), float(dy)

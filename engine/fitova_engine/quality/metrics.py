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


@dataclass(frozen=True)
class Registration:
    dx: float
    dy: float
    rotation_deg: float
    scale: float
    inliers: int

    def displacement_px(self, height: int) -> float:
        """Max displacement of the image corners/edges implied by the similarity transform."""
        rot = abs(np.radians(self.rotation_deg)) * height / 2
        zoom = abs(self.scale - 1.0) * height / 2
        return float(np.hypot(self.dx, self.dy) + rot + zoom)


_ORB = None


def register_background(ref: np.ndarray, ref_bg: np.ndarray | None, cur: np.ndarray, cur_bg: np.ndarray | None,
                        min_inliers: int = 15) -> Registration | None:
    """Similarity transform of the static background between a reference frame and the current frame.

    Used to detect camera movement in self-rotation capture. Comparing every frame with
    one reference (not frame-to-frame) catches slow drift that per-pair checks miss.
    ``*_bg`` are boolean background masks (True = not the person). Returns None when the
    background has too little texture to decide: callers must treat that as not assessed.
    """
    global _ORB
    _ORB = _ORB or cv2.ORB_create(2000)
    g = lambda im: im if im.ndim == 2 else cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)  # noqa: E731
    m = lambda bg: None if bg is None else bg.astype(np.uint8) * 255  # noqa: E731
    k1, d1 = _ORB.detectAndCompute(g(ref), m(ref_bg))
    k2, d2 = _ORB.detectAndCompute(g(cur), m(cur_bg))
    if d1 is None or d2 is None or len(k1) < min_inliers or len(k2) < min_inliers:
        return None
    matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
    if len(matches) < min_inliers:
        return None
    a = np.float32([k1[x.queryIdx].pt for x in matches])
    b = np.float32([k2[x.trainIdx].pt for x in matches])
    M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2.0)
    if M is None or inl is None or int(inl.sum()) < min_inliers:
        return None
    scale = float(np.hypot(M[0, 0], M[1, 0]))
    rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
    return Registration(float(M[0, 2]), float(M[1, 2]), rot, scale, int(inl.sum()))


@dataclass(frozen=True)
class LowerSilhouette:
    """Silhouette cross-section at mid-shin height in a frontal or back view.

    Fitted trousers or leggings show two separate legs (two runs). A long robe,
    abaya, jilbab or full skirt shows a single wide run, and then the silhouette
    describes the garment, not the legs.
    """

    runs: int
    widest_to_hip_ratio: float  # widest run / silhouette width at mid-height

    @property
    def single_wide_run(self) -> bool:
        return self.runs == 1 and self.widest_to_hip_ratio >= 0.5


def lower_silhouette(mask: np.ndarray, level: float = 0.86, min_run_px: int = 4) -> LowerSilhouette | None:
    """Analyse the silhouette at ``level`` of the body's vertical extent (0 = head top, 1 = soles).

    Returns None when the mask is empty or too small to judge.
    """
    m = np.asarray(mask) > 0.5
    if m.ndim == 3:
        m = m[..., 0]
    rows = np.where(m.any(axis=1))[0]
    if rows.size < 40:
        return None
    top, bot = int(rows[0]), int(rows[-1])
    y = int(top + level * (bot - top))
    band = m[max(0, y - 2): y + 3].any(axis=0).astype(np.int8)
    edges = np.diff(np.concatenate([[0], band, [0]]))
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0]
    widths = [int(e - s) for s, e in zip(starts, ends) if e - s >= min_run_px]
    hip = int(m[int(top + 0.5 * (bot - top))].sum())
    if not widths or hip < min_run_px:
        return None
    return LowerSilhouette(runs=len(widths), widest_to_hip_ratio=max(widths) / hip)

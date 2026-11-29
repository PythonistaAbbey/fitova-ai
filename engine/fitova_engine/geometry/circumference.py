"""Circumference extraction.

Two independent methods, deliberately kept separate so they can cross-check each other:

1. ``section_circumference`` — plane cross-section of a reconstructed mesh. A tape
   measure bridges concavities (e.g. between the shoulder blades or under the bust),
   so the tailoring circumference is the perimeter of the convex hull of the closed
   section contour, not the raw contour length. Both are returned.

2. ``cauchy_perimeter`` — model-free estimate from multi-view silhouettes. By Cauchy's
   surface-area formula, the perimeter of a convex planar body equals the integral of
   its width function over [0, pi):  P = ∫ w(θ) dθ  (= π · mean width). In a
   self-rotation video at a fixed body height, each frame's silhouette width at that
   height is w(θ) for the current body yaw θ. The convex-hull perimeter is exactly what
   a tape measures, so this needs no parametric body model and no SMPL licence.
   Approximation: orthographic projection; perspective correction is applied upstream.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon


@dataclass(frozen=True)
class SectionResult:
    tape_circumference: float  # convex hull perimeter, mesh units
    contour_length: float  # raw closed contour length, mesh units
    n_loops: int  # loops found in the plane (before selection)
    area: float


def _plane_basis(normal: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = normal / np.linalg.norm(normal)
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, a)
    u /= np.linalg.norm(u)
    return u, np.cross(n, u)


def _chain_segments(segs2d: np.ndarray, tol: float) -> list[np.ndarray]:
    """Join unordered 2D segments into closed loops by endpoint matching."""
    key = lambda p: (int(round(p[0] / tol)), int(round(p[1] / tol)))  # noqa: E731
    adj: dict[tuple[int, int], list[int]] = {}
    for i, (a, b) in enumerate(segs2d):
        adj.setdefault(key(a), []).append(i)
        adj.setdefault(key(b), []).append(i)
    used = np.zeros(len(segs2d), bool)
    loops = []
    for start in range(len(segs2d)):
        if used[start]:
            continue
        used[start] = True
        pts = [segs2d[start][0], segs2d[start][1]]
        cur = key(pts[-1])
        first = key(pts[0])
        while cur != first:
            nxt = next((j for j in adj.get(cur, []) if not used[j]), None)
            if nxt is None:
                break
            used[nxt] = True
            a, b = segs2d[nxt]
            p = b if key(a) == cur else a
            pts.append(p)
            cur = key(p)
        if cur == first and len(pts) >= 4:
            loops.append(np.asarray(pts[:-1]))
    return loops


def section_circumference(mesh, origin, normal, seed_point=None) -> SectionResult:
    """Cut ``mesh`` (a trimesh.Trimesh) with a plane and measure the selected loop.

    ``seed_point`` (3D) selects the loop containing it (e.g. the torso centre so that
    arms crossing the same plane are excluded). Without a seed the largest-area loop
    is used.
    """
    from trimesh.intersections import mesh_plane

    origin = np.asarray(origin, float)
    normal = np.asarray(normal, float)
    segs = mesh_plane(mesh, normal, origin)
    if len(segs) == 0:
        raise ValueError("plane does not intersect mesh")
    u, v = _plane_basis(normal)
    rel = segs - origin
    s2 = np.stack([rel @ u, rel @ v], axis=-1)
    scale = float(np.ptp(s2.reshape(-1, 2), axis=0).max())
    loops = _chain_segments(s2, tol=max(scale * 1e-7, 1e-12))
    polys = [Polygon(lp) for lp in loops]
    polys = [p if p.is_valid else p.buffer(0) for p in polys]
    polys = [p for p in polys if p.area > 0]
    if not polys:
        raise ValueError("no closed section loops")
    if seed_point is not None:
        sp = np.asarray(seed_point, float) - origin
        pt = Point(sp @ u, sp @ v)
        chosen = [p for p in polys if p.contains(pt)]
        if not chosen:
            raise ValueError("seed point not inside any section loop")
        poly = min(chosen, key=lambda p: p.area)
    else:
        poly = max(polys, key=lambda p: p.area)
    hull = MultiPoint(np.asarray(poly.exterior.coords)).convex_hull
    return SectionResult(float(hull.length), float(poly.exterior.length), len(polys), float(poly.area))


@dataclass(frozen=True)
class CauchyResult:
    perimeter: float
    max_gap_deg: float
    n_views: int


def cauchy_perimeter(yaw_deg, widths, max_gap_deg: float = 30.0) -> CauchyResult:
    """Convex perimeter from silhouette widths observed at body yaw angles.

    Widths are π-periodic (w(θ) = w(θ+180°)), so angles are folded into [0,180).
    Integration is periodic trapezoidal; raises if coverage has a gap > ``max_gap_deg``
    because the integral would then be extrapolation.
    """
    th = np.mod(np.radians(np.asarray(yaw_deg, float)), np.pi)
    w = np.asarray(widths, float)
    if th.shape != w.shape or th.size < 3:
        raise ValueError("need >=3 matching angle/width samples")
    if np.any(w <= 0):
        raise ValueError("widths must be positive")
    order = np.argsort(th)
    th, w = th[order], w[order]
    # merge near-duplicate angles by averaging
    keep_t, keep_w = [th[0]], [[w[0]]]
    for t, x in zip(th[1:], w[1:]):
        if t - keep_t[-1] < 1e-6:
            keep_w[-1].append(x)
        else:
            keep_t.append(t)
            keep_w.append([x])
    th = np.array(keep_t)
    w = np.array([np.mean(x) for x in keep_w])
    gaps = np.diff(np.concatenate([th, [th[0] + np.pi]]))
    gap = float(np.degrees(gaps.max()))
    if gap > max_gap_deg:
        raise ValueError(f"angular coverage gap {gap:.1f} deg exceeds {max_gap_deg} deg")
    w_next = np.roll(w, -1)
    P = float(np.sum(gaps * (w + w_next) / 2.0))
    return CauchyResult(P, gap, int(th.size))

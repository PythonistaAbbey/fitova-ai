"""Linear, path and angular measurements on calibrated 3D points (cm after scaling)."""
from __future__ import annotations

import math

import numpy as np


def distance(a, b) -> float:
    return float(np.linalg.norm(np.asarray(b, float) - np.asarray(a, float)))


def polyline_length(points) -> float:
    p = np.asarray(points, float)
    if len(p) < 2:
        raise ValueError("need >= 2 points")
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def vertical_distance(a, b, up=(0.0, 1.0, 0.0)) -> float:
    """Distance between a and b projected on the body's vertical axis ``up``."""
    u = np.asarray(up, float)
    u = u / np.linalg.norm(u)
    return float(abs((np.asarray(a, float) - np.asarray(b, float)) @ u))


def angle_below_horizontal_deg(inner, outer, up=(0.0, 1.0, 0.0)) -> float:
    """Shoulder-slope style angle of the inner->outer segment below horizontal (positive = sloping down)."""
    v = np.asarray(outer, float) - np.asarray(inner, float)
    u = np.asarray(up, float)
    u = u / np.linalg.norm(u)
    vert = float(v @ u)
    horiz = float(np.linalg.norm(v - vert * u))
    return math.degrees(math.atan2(-vert, horiz))

"""Printed ChArUco calibration target: generation, detection, pose and ground-plane metrology.

Why a ground plane and not "pixels per mm at the marker"?
A marker only gives a valid pixel scale at its own depth. A body standing 30 cm
behind or in front of it is at a different depth, so its pixel scale differs
(perspective). Instead we place the board flat on the floor where the customer
stands, recover the floor plane metrically (needs camera intrinsics), and measure
vertical extents above that plane by single-view metrology.

Assumptions (all surfaced to the caller):
* camera intrinsics are known (from device metadata/profile or a calibration step);
* the board lies flat on the same floor plane the feet stand on;
* the person stands upright so the vertex lies on the floor normal through the
  floor contact point (posture error is part of measured uncertainty, see the
  validation protocol).
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

# Board definition. Changing any value is a new board version: printed sheets carry the version.
BOARD_VERSION = "fitova-charuco-v1"
DICTIONARY = cv2.aruco.DICT_5X5_100
SQUARES_X, SQUARES_Y = 5, 7
SQUARE_MM = 30.0
MARKER_MM = 22.0
PRINT_CHECK_LINE_MM = 100.0  # the user verifies this printed line with a ruler


def make_board() -> cv2.aruco.CharucoBoard:
    d = cv2.aruco.getPredefinedDictionary(DICTIONARY)
    return cv2.aruco.CharucoBoard((SQUARES_X, SQUARES_Y), SQUARE_MM, MARKER_MM, d)


def render_sheet(dpi: int = 300) -> np.ndarray:
    """Render an A4 printable sheet (grayscale) at ``dpi`` with the board and a 100 mm check line."""
    px_per_mm = dpi / 25.4
    a4_w, a4_h = int(round(210 * px_per_mm)), int(round(297 * px_per_mm))
    sheet = np.full((a4_h, a4_w), 255, np.uint8)
    bw, bh = int(round(SQUARES_X * SQUARE_MM * px_per_mm)), int(round(SQUARES_Y * SQUARE_MM * px_per_mm))
    board_img = make_board().generateImage((bw, bh), marginSize=0)
    x0, y0 = (a4_w - bw) // 2, int(round(15 * px_per_mm))
    sheet[y0:y0 + bh, x0:x0 + bw] = board_img
    # 100 mm verification line with end ticks
    ly = y0 + bh + int(round(15 * px_per_mm))
    lx0 = (a4_w - int(round(PRINT_CHECK_LINE_MM * px_per_mm))) // 2
    lx1 = lx0 + int(round(PRINT_CHECK_LINE_MM * px_per_mm))
    cv2.line(sheet, (lx0, ly), (lx1, ly), 0, max(1, dpi // 150))
    for x in (lx0, lx1):
        cv2.line(sheet, (x, ly - int(4 * px_per_mm)), (x, ly + int(4 * px_per_mm)), 0, max(1, dpi // 150))
    cv2.putText(sheet, f"{BOARD_VERSION}  Print at 100% scale. This line must measure exactly 100 mm.",
                (int(10 * px_per_mm), ly + int(12 * px_per_mm)), cv2.FONT_HERSHEY_SIMPLEX,
                dpi / 600, 0, max(1, dpi // 300), cv2.LINE_AA)
    return sheet


@dataclass(frozen=True)
class BoardDetection:
    corners_px: np.ndarray  # (N,2)
    object_mm: np.ndarray  # (N,3) board-frame coordinates, z=0
    n_corners: int


def detect(image: np.ndarray, min_corners: int = 6) -> BoardDetection | None:
    gray = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    board = make_board()
    cc, ci, _, _ = cv2.aruco.CharucoDetector(board).detectBoard(gray)
    if cc is None or len(cc) < min_corners:
        return None
    obj, img = board.matchImagePoints(cc, ci)
    return BoardDetection(img.reshape(-1, 2).astype(np.float64), obj.reshape(-1, 3).astype(np.float64), len(cc))


@dataclass(frozen=True)
class PlanePose:
    R: np.ndarray  # board->camera rotation
    t: np.ndarray  # board origin in camera frame (mm)
    reprojection_rmse_px: float

    @property
    def normal_cam(self) -> np.ndarray:
        """Board-plane normal (board +z) in camera coordinates."""
        return self.R[:, 2]


def estimate_pose(det: BoardDetection, K: np.ndarray, dist: np.ndarray | None = None) -> PlanePose:
    dist = np.zeros(5) if dist is None else dist
    ok, rvec, tvec = cv2.solvePnP(det.object_mm, det.corners_px, K, dist, flags=cv2.SOLVEPNP_IPPE)
    if not ok:
        raise RuntimeError("solvePnP failed")
    proj, _ = cv2.projectPoints(det.object_mm, rvec, tvec, K, dist)
    rmse = float(np.sqrt(np.mean(np.sum((proj.reshape(-1, 2) - det.corners_px) ** 2, axis=1))))
    R, _ = cv2.Rodrigues(rvec)
    return PlanePose(R, tvec.reshape(3), rmse)


def _ray(K: np.ndarray, px: np.ndarray) -> np.ndarray:
    v = np.linalg.solve(K, np.array([px[0], px[1], 1.0]))
    return v / np.linalg.norm(v)


def floor_point(K: np.ndarray, pose: PlanePose, px: np.ndarray) -> np.ndarray:
    """Back-project an image pixel onto the floor plane; returns camera-frame point (mm)."""
    r = _ray(K, px)
    n = pose.normal_cam
    denom = float(n @ r)
    if abs(denom) < 1e-9:
        raise ValueError("ray parallel to floor plane")
    s = float(n @ pose.t) / denom
    if s <= 0:
        raise ValueError("floor intersection behind camera")
    return s * r


def height_above_floor(K: np.ndarray, pose: PlanePose, floor_px: np.ndarray, top_px: np.ndarray) -> float:
    """Height (mm) of the point imaged at ``top_px`` that lies on the floor normal through ``floor_px``.

    Solves the closest approach between the camera ray through ``top_px`` and the
    vertical line through the back-projected floor point.
    """
    P = floor_point(K, pose, floor_px)
    n = pose.normal_cam
    # Choose the normal direction pointing toward the camera side (upwards from floor).
    if n @ (-P) < 0:
        n = -n
    r = _ray(K, top_px)
    # minimise |P + h n - s r|  over h, s
    A = np.stack([n, -r], axis=1)
    sol, *_ = np.linalg.lstsq(A, -P, rcond=None)
    return float(sol[0])

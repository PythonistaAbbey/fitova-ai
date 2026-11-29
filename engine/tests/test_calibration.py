import cv2
import numpy as np
import pytest

from fitova_engine.calibration import CalibrationGrade, CalibrationSource as S, combine, scale_from_reference
from fitova_engine.calibration import charuco


def test_no_calibration_is_insufficient():
    r = combine([])
    assert r.grade == CalibrationGrade.INSUFFICIENT and not r.allows_absolute_measurements


def test_self_reported_height_alone_is_grade_c_with_assumptions_disclosed():
    e = scale_from_reference(172.0, 1.72, S.KNOWN_HEIGHT_SELF_REPORTED, model_rel_sigma=0.002)
    r = combine([e])
    assert r.grade == CalibrationGrade.C
    assert r.cm_per_unit == pytest.approx(100.0)
    assert any("self-reported" in x for x in r.reasons)
    assert any("assumption" in x for x in r.reasons)


def test_verified_independent_sources_combine_to_better_grade():
    a = scale_from_reference(172.0, 1.72, S.KNOWN_HEIGHT_VERIFIED, 0.002, reference_sigma_cm=0.3)
    b = scale_from_reference(80.0, 0.8005, S.TAPE_MEASUREMENT, 0.003, reference_sigma_cm=0.3)
    r = combine([a, b])
    assert r.consistent
    assert r.grade in (CalibrationGrade.A, CalibrationGrade.B)
    assert r.rel_sigma < min(a.rel_sigma, b.rel_sigma)


def test_conflicting_sources_are_not_averaged():
    a = scale_from_reference(172.0, 1.72, S.KNOWN_HEIGHT_VERIFIED, 0.002, reference_sigma_cm=0.3)
    b = scale_from_reference(80.0, 0.75, S.TAPE_MEASUREMENT, 0.003, reference_sigma_cm=0.3)  # 6.7% off
    r = combine([a, b])
    assert not r.consistent and r.grade == CalibrationGrade.INSUFFICIENT and r.cm_per_unit is None


def test_implausible_reported_height_rejected():
    with pytest.raises(ValueError):
        scale_from_reference(17.2, 1.72, S.KNOWN_HEIGHT_SELF_REPORTED, 0.002)


def test_printable_sheet_is_a4_and_board_detectable():
    sheet = charuco.render_sheet(dpi=200)
    assert sheet.shape == (round(297 * 200 / 25.4), round(210 * 200 / 25.4))
    det = charuco.detect(sheet)
    assert det is not None and det.n_corners == (charuco.SQUARES_X - 1) * (charuco.SQUARES_Y - 1)


def _synthetic_floor_scene():
    """Camera 1.0 m above the floor, board lying flat 1.0-1.2 m ahead. Returns image, K, R, t."""
    W, H, f = 3000, 4000, 2800.0
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    pitch = np.radians(15)  # camera tilted down
    Rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
    # Paper lying on the floor, readable from the camera: board x = camera x, board y (down the
    # page) points toward the camera, board z = x * y points into the floor.
    R0 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    R = Rx @ R0
    t_world = np.array([-75.0, 1000.0, 1210.0])  # board origin in untilted camera coords (y down)
    t = Rx @ t_world
    bw, bh = 1500, 2100
    board_img = charuco.make_board().generateImage((bw, bh), marginSize=0)
    ppm = bw / (charuco.SQUARES_X * charuco.SQUARE_MM)
    Smm = np.array([[1 / ppm, 0, 0.5 / ppm], [0, 1 / ppm, 0.5 / ppm], [0, 0, 1]])
    Hm = K @ np.column_stack([R[:, 0], R[:, 1], t]) @ Smm
    img = cv2.warpPerspective(board_img, Hm, (W, H), flags=cv2.INTER_AREA, borderValue=255)
    return img, K, R, t


def _project(K, R, t, X):
    x = K @ (R @ X + t)
    return x[:2] / x[2]


def test_floor_board_pose_and_height_metrology():
    img, K, R, t = _synthetic_floor_scene()
    det = charuco.detect(img)
    assert det is not None and det.n_corners >= 12
    pose = charuco.estimate_pose(det, K)
    assert pose.reprojection_rmse_px < 1.0
    assert np.linalg.norm(pose.t - t) / np.linalg.norm(t) < 0.01
    # A person standing on the floor 1.5 m beyond the board's far edge, vertex 1750 mm above floor
    # (board z points into the floor, so "up" is -z).
    foot = np.array([75.0, -1500.0, 0.0])
    head = np.array([75.0, -1500.0, -1750.0])
    h = charuco.height_above_floor(K, pose, _project(K, R, t, foot), _project(K, R, t, head))
    assert h == pytest.approx(1750.0, rel=0.01)

import numpy as np
import pytest

from fitova_engine.pipeline.pose import IDX, PoseObservation, orientation_bin, yaw_degrees


def world_for_yaw(yaw_deg):
    """Hip/shoulder world landmarks for a body rotated by yaw (test fixture)."""
    w = np.zeros((33, 3))
    t = np.radians(yaw_deg)
    # facing camera: person's right side at image-left (-x). Rotate about vertical axis.
    right = np.array([-np.cos(t), 0, np.sin(t)]) * 0.18
    for part, y in (("shoulder", -0.5), ("hip", 0.0)):
        w[IDX[f"right_{part}"]] = right + [0, y, 0]
        w[IDX[f"left_{part}"]] = -right + [0, y, 0]
    return PoseObservation(np.zeros((33, 3)), world_xyz=w)


@pytest.mark.parametrize("yaw,bin_", [(0, "front"), (180, "back"), (90, "side_left"), (-90, "side_right"),
                                       (45, "diagonal_front_left"), (-135, "diagonal_back_right")])
def test_yaw_and_bins(yaw, bin_):
    y = yaw_degrees(world_for_yaw(yaw))
    assert abs(((y - yaw + 180) % 360) - 180) < 1e-6
    assert orientation_bin(y) == bin_


@pytest.mark.network
def test_mediapipe_adapter_on_blank_image_finds_nobody():
    pytest.importorskip("mediapipe")
    from fitova_engine.pipeline.pose import MediaPipePoseDetector

    try:
        det = MediaPipePoseDetector("lite")
    except OSError as e:  # no network, or no GPU/EGL runtime in this environment
        pytest.skip(f"MediaPipe unavailable here: {e}")
    res = det.detect(np.full((640, 480, 3), 200, np.uint8))
    det.close()
    assert res.people == []


def test_mediapipe_mask_shape_is_normalised_to_2d():
    from fitova_engine.pipeline.pose import to_2d_mask
    assert to_2d_mask(np.zeros((640, 360, 1))).shape == (640, 360)
    assert to_2d_mask(np.zeros((640, 360))).shape == (640, 360)
    with pytest.raises(ValueError):
        to_2d_mask(np.zeros((640, 360, 3)))

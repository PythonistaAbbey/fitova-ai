import numpy as np
import pytest

from fitova_engine.pipeline.pose import IDX, FramePoses, PoseObservation


def make_pose(arm_abduction=0.08, top=0.1, bottom=0.9, visibility=0.99, cx=0.5):
    """Synthetic frontal pose in normalised coords (y down). Not a real detection: test fixture only."""
    h = bottom - top
    p = np.zeros((33, 3))
    p[:, 2] = visibility

    def put(name, x, y):
        p[IDX[name], :2] = (x, y)

    put("nose", cx, top + 0.06 * h)
    for n in ["left_eye_inner", "left_eye", "left_eye_outer", "right_eye_inner", "right_eye", "right_eye_outer",
              "left_ear", "right_ear", "mouth_left", "mouth_right"]:
        put(n, cx, top + 0.06 * h)
    sy, hy, ky, ay = top + 0.18 * h, top + 0.52 * h, top + 0.75 * h, top + 0.96 * h
    for side, sgn in (("left", 1), ("right", -1)):
        put(f"{side}_shoulder", cx + sgn * 0.08, sy)
        put(f"{side}_elbow", cx + sgn * (0.08 + arm_abduction), sy + 0.17 * h)
        put(f"{side}_wrist", cx + sgn * (0.08 + 1.6 * arm_abduction), sy + 0.33 * h)
        for f in ("pinky", "index", "thumb"):
            put(f"{side}_{f}", cx + sgn * (0.08 + 1.7 * arm_abduction), sy + 0.37 * h)
        put(f"{side}_hip", cx + sgn * 0.05, hy)
        put(f"{side}_knee", cx + sgn * 0.05, ky)
        put(f"{side}_ankle", cx + sgn * 0.05, ay)
        put(f"{side}_heel", cx + sgn * 0.05, bottom - 0.005)
        put(f"{side}_foot_index", cx + sgn * 0.06, bottom)
    return PoseObservation(p, detector="synthetic-test-fixture")


@pytest.fixture
def good_frame_poses():
    return FramePoses(1080, 1920, [make_pose()])

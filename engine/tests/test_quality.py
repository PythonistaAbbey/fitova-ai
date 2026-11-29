import cv2
import numpy as np

from conftest import make_pose
from fitova_engine.pipeline.pose import FramePoses
from fitova_engine.quality import IssueCode, assess_capture, assess_frame
from fitova_engine.quality.metrics import frame_metrics, global_shift


def textured(seed=0, shape=(1280, 720), mean=128):
    rng = np.random.default_rng(seed)
    base = rng.normal(mean, 40, (shape[0] // 8, shape[1] // 8))
    img = cv2.resize(np.clip(base, 0, 255).astype(np.uint8), (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)


def codes(report):
    return {i.code for i in report.issues}


def test_good_frame_passes(good_frame_poses):
    r = assess_frame(frame_metrics(textured()), good_frame_poses)
    assert not r.blocking, r.issues


def test_dark_and_blurred_frames_are_blocked(good_frame_poses):
    dark = (textured() * 0.2).astype(np.uint8)
    assert IssueCode.LOW_LIGHT in codes(assess_frame(frame_metrics(dark), good_frame_poses))
    blurred = cv2.GaussianBlur(textured(), (0, 0), 12)
    r = assess_frame(frame_metrics(blurred), good_frame_poses)
    assert IssueCode.MOTION_BLUR in codes(r) and r.blocking


def test_framing_people_and_arms():
    m = frame_metrics(textured())
    assert IssueCode.FEET_OUT_OF_FRAME in codes(assess_frame(m, FramePoses(1080, 1920, [make_pose(bottom=1.0)])))
    assert IssueCode.HEAD_OUT_OF_FRAME in codes(assess_frame(m, FramePoses(1080, 1920, [make_pose(top=0.0)])))
    assert IssueCode.MULTIPLE_PEOPLE in codes(assess_frame(m, FramePoses(1080, 1920, [make_pose(), make_pose(cx=0.2)])))
    assert IssueCode.ARMS_TOO_CLOSE in codes(assess_frame(m, FramePoses(1080, 1920, [make_pose(arm_abduction=0.0)])))
    assert IssueCode.NO_PERSON in codes(assess_frame(m, FramePoses(1080, 1920, [])))
    assert IssueCode.OCCLUDED_LANDMARKS in codes(assess_frame(m, FramePoses(1080, 1920, [make_pose(visibility=0.1)])))


def test_camera_shift_is_measured():
    a = textured(1)
    M = np.float32([[1, 0, 6], [0, 1, -4]])
    b = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderMode=cv2.BORDER_REFLECT)
    dx, dy = global_shift(a, b)
    assert abs(dx - 6) < 0.5 and abs(dy + 4) < 0.5


def test_capture_level_checks():
    ok_frames = []
    r = assess_capture(ok_frames, ["front", "diagonal_front_left"], [0.5, 4.2], [1000, 1100], has_calibration=False)
    c = codes(r)
    assert {IssueCode.INSUFFICIENT_VIEWS, IssueCode.CAMERA_MOVED, IssueCode.DISTANCE_CHANGED,
            IssueCode.MISSING_CALIBRATION} <= c
    # unimplemented checks are reported, never silently passed
    assert IssueCode.NOT_ASSESSED in c


def test_t_pose_is_flagged():
    from conftest import make_pose
    m = frame_metrics(textured())
    # elbows level with shoulders: arms straight out
    p = make_pose()
    from fitova_engine.pipeline.pose import IDX
    for side, sgn in (("left", 1), ("right", -1)):
        sh = p.image_xyv[IDX[f"{side}_shoulder"]]
        p.image_xyv[IDX[f"{side}_elbow"], :2] = (sh[0] + sgn * 0.12, sh[1])
    assert IssueCode.ARMS_TOO_HIGH in codes(assess_frame(m, FramePoses(1080, 1920, [p])))


def _scene(seed=3, shape=(640, 360)):
    rng = np.random.default_rng(seed)
    base = cv2.resize(rng.integers(0, 255, (shape[0] // 6, shape[1] // 6), dtype=np.uint8), (shape[1], shape[0]),
                      interpolation=cv2.INTER_NEAREST)
    return cv2.GaussianBlur(base, (3, 3), 0)


def test_background_registration_detects_slow_camera_drift_but_ignores_the_person():
    from fitova_engine.quality.metrics import register_background
    bg = _scene()
    h, w = bg.shape
    ref = bg.copy()
    person = np.zeros_like(bg, bool)
    person[150:560, 130:230] = True
    ref[person] = 30
    # person moves a lot, camera static -> ~0
    cur = bg.copy()
    moved = np.roll(person, 40, axis=1)
    cur[moved] = 200
    r = register_background(ref, ~person, cur, ~moved)
    assert r is not None and r.displacement_px(h) < 1.0
    # camera drifts 8 px right, 4 px down
    M = np.float32([[1, 0, 8], [0, 1, 4]])
    drift = cv2.warpAffine(bg, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    r2 = register_background(bg, None, drift, None)
    assert r2 is not None and abs(r2.dx - 8) < 1 and abs(r2.dy - 4) < 1


def test_registration_refuses_textureless_background():
    from fitova_engine.quality.metrics import register_background
    flat = np.full((640, 360), 180, np.uint8)
    assert register_background(flat, None, flat, None) is None


def test_capture_drift_rule():
    r = assess_capture([], ["front", "back", "side_left", "side_right"], [], [], True, camera_drift_frac=[0.001, 0.02])
    assert IssueCode.CAMERA_MOVED in codes(r)
    r = assess_capture([], ["front", "back", "side_left", "side_right"], [], [], True, camera_drift_frac=[None, None, 0.0])
    assert IssueCode.CAMERA_MOVED not in codes(r)
    assert any(i.code == IssueCode.NOT_ASSESSED and "drift" in i.detail for i in r.issues)


def _silhouette(legs_apart: bool, h: int = 400, w: int = 200) -> np.ndarray:
    m = np.zeros((h, w), np.float32)
    m[20:60, 85:115] = 1  # head
    m[60:220, 60:140] = 1  # torso and hips
    if legs_apart:
        m[220:390, 62:95] = 1
        m[220:390, 105:138] = 1
    else:
        m[220:390, 55:145] = 1  # robe or long skirt to the floor
    return m


def test_lower_silhouette_separates_legs_from_robe():
    from fitova_engine.quality.metrics import lower_silhouette

    legs = lower_silhouette(_silhouette(True))
    robe = lower_silhouette(_silhouette(False))
    assert legs.runs == 2 and not legs.single_wide_run
    assert robe.runs == 1 and robe.single_wide_run
    assert lower_silhouette(np.zeros((100, 100))) is None
    # (H, W, 1) masks from MediaPipe are accepted
    assert lower_silhouette(_silhouette(False)[..., None]).single_wide_run


def test_loose_lower_garment_makes_lower_girths_manual():
    from fitova_engine.quality import manual_required_measurements

    r = assess_capture([], [], [], [], True, lower_merged_knee=[True] * 8 + [False] * 2,
                       lower_merged_shin=[True] * 8 + [False] * 2)
    issue = next(i for i in r.issues if i.code == IssueCode.LOOSE_LOWER_GARMENT)
    assert issue.severity.value == "warning"  # lengths remain measurable
    manual = manual_required_measurements(r)
    assert {"seat_circ", "inseam", "calf_circ"} <= manual and "stature" not in manual

    fitted = assess_capture([], [], [], [], True, lower_merged_knee=[False] * 9 + [True],
                            lower_merged_shin=[False] * 10)
    assert IssueCode.LOOSE_LOWER_GARMENT not in codes(fitted)
    assert not manual_required_measurements(fitted)

    few = assess_capture([], [], [], [], True, lower_merged_knee=[True, True])
    assert any(i.code == IssueCode.NOT_ASSESSED and "loose lower" in i.detail for i in few.issues)


def test_affected_ids_exist_in_registry():
    from fitova_engine.quality.assess import LOOSE_LOWER_AFFECTED
    from fitova_engine.registry import load_registry

    ids = {d.id.removesuffix("_left").removesuffix("_right") for d in load_registry().definitions}
    assert set(LOOSE_LOWER_AFFECTED) <= ids


def test_tracking_instability_blocks():
    r = assess_capture([], [], [], [], True, tracking_lost=[True] * 3 + [False] * 17)
    assert IssueCode.TRACKING_UNSTABLE in codes(r) and r.blocking
    ok = assess_capture([], [], [], [], True, tracking_lost=[True] + [False] * 19)
    assert IssueCode.TRACKING_UNSTABLE not in codes(ok)


def test_single_drift_spike_is_noise_but_sustained_drift_blocks():
    bins = ["front", "back", "side_left", "side_right"]
    spike = assess_capture([], bins, [], [], True, camera_drift_frac=[0.003, 0.004, 0.011, 0.005, 0.004])
    assert IssueCode.CAMERA_MOVED not in codes(spike)
    held = assess_capture([], bins, [], [], True, camera_drift_frac=[0.003, 0.012, 0.015, 0.02, 0.004])
    assert IssueCode.CAMERA_MOVED in codes(held)


def test_frequent_frame_issue_is_summarised():
    from fitova_engine.quality.assess import QualityReport, Severity

    bad = QualityReport(); bad.add(IssueCode.FEET_OUT_OF_FRAME, Severity.BLOCKING)
    good = QualityReport()
    r = assess_capture([bad, good, good], ["front"], [], [], True)
    w = [i for i in r.issues if i.code == IssueCode.FEET_OUT_OF_FRAME]
    assert w and w[0].severity == Severity.WARNING and "33%" in w[0].detail
    assert IssueCode.FEET_OUT_OF_FRAME not in codes(assess_capture([bad] + [good] * 4, ["front"], [], [], True))


def test_knee_length_skirt_keeps_calves_automatic():
    from fitova_engine.quality import manual_required_measurements

    r = assess_capture([], [], [], [], True, lower_merged_knee=[True] * 10, lower_merged_shin=[False] * 10)
    manual = manual_required_measurements(r)
    assert {"seat_circ", "knee_circ", "inseam"} <= manual
    assert "calf_circ" not in manual and "ankle_circ" not in manual


def test_skirt_silhouette_merges_at_knee_but_not_shin():
    from fitova_engine.quality.metrics import lower_silhouette

    m = _silhouette(True)
    m[220:330, 50:150] = 1  # knee-length flared skirt over separate legs
    assert lower_silhouette(m, level=0.72).single_wide_run
    assert not lower_silhouette(m, level=0.86).single_wide_run

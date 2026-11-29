"""Scan quality assessment: turns metrics and pose observations into coded issues.

Each issue has a stable code (for analytics and i18n), a severity, and a
user-facing guidance key. BLOCKING issues mean the frame or capture must not be
used for production measurements.

All thresholds live in ``THRESHOLDS`` and are PROVISIONAL engineering defaults to
be tuned in the Milestone 2 capture experiments (docs/VALIDATION_PROTOCOL.md §4).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum

import numpy as np

from ..pipeline.pose import REQUIRED_BINS, FramePoses, PoseObservation
from .metrics import FrameMetrics

THRESHOLDS_VERSION = "q-0.2.0-provisional"
THRESHOLDS = {
    "min_sharpness": 60.0,  # Laplacian variance at 720p
    "min_mean_luma": 70.0,
    "max_mean_luma": 210.0,
    "max_dark_fraction": 0.25,
    "max_bright_fraction": 0.10,
    "min_landmark_visibility": 0.5,
    "frame_margin": 0.02,  # normalised; head/feet must be at least this far inside the frame
    "min_body_height_fraction": 0.55,
    "max_body_height_fraction": 0.95,
    "min_arm_abduction_deg": 12.0,
    "max_arm_abduction_deg": 60.0,  # protocol is an A-pose (~20-30 deg); a T-pose distorts shoulders and chest
    "max_camera_shift_px": 3.0,  # per sampled frame pair, self-rotation mode
    "max_camera_drift_frac": 0.01,  # background displacement vs the first frame, as a fraction of frame height
    "max_scale_change": 0.06,  # relative change of body pixel height across capture (distance consistency)
    "max_loose_lower_share": 0.6,  # share of front/back frames whose legs merge into one wide silhouette
    "knee_level": 0.72,  # silhouette levels (0 = head top, 1 = soles) checked for separate legs
    "shin_level": 0.86,
    "min_frontal_frames_for_garment_check": 5,
    "max_tracking_loss_share": 0.10,  # share of frames with no person or more than one person detected
    "frequent_frame_issue_share": 0.25,  # per-frame issue seen this often is repeated as a capture-level warning
}

# Measurements hidden when the legs merge into one silhouette at knee level
# (skirt, dress, robe, abaya, wide trousers). Lengths that end at the floor or at
# landmarks above the hip remain measurable.
KNEE_LEVEL_AFFECTED = (
    "full_hip_circ", "seat_circ", "upper_thigh_circ", "mid_thigh_circ", "knee_circ",
    "inseam", "front_rise", "back_rise", "crotch_depth",
)
# Additionally hidden when the garment reaches the shins (floor-length robe, maxi skirt).
SHIN_LEVEL_AFFECTED = ("calf_circ", "ankle_circ")
LOOSE_LOWER_AFFECTED = KNEE_LEVEL_AFFECTED + SHIN_LEVEL_AFFECTED


class Severity(str, Enum):
    BLOCKING = "blocking"
    WARNING = "warning"


class IssueCode(str, Enum):
    NO_PERSON = "no_person"
    MULTIPLE_PEOPLE = "multiple_people"
    HEAD_OUT_OF_FRAME = "head_out_of_frame"
    FEET_OUT_OF_FRAME = "feet_out_of_frame"
    TOO_CLOSE = "too_close"
    TOO_FAR = "too_far"
    LOW_LIGHT = "low_light"
    OVEREXPOSED = "overexposed"
    MOTION_BLUR = "motion_blur"
    OCCLUDED_LANDMARKS = "occluded_landmarks"
    ARMS_TOO_CLOSE = "arms_too_close"
    ARMS_TOO_HIGH = "arms_too_high"
    CAMERA_MOVED = "camera_moved"
    DISTANCE_CHANGED = "distance_changed"
    TRACKING_UNSTABLE = "tracking_unstable"
    LOOSE_LOWER_GARMENT = "loose_lower_garment"
    INSUFFICIENT_VIEWS = "insufficient_views"
    MISSING_CALIBRATION = "missing_calibration"
    NOT_ASSESSED = "not_assessed"  # a check we cannot perform yet; never silently "passes"


GUIDANCE = {  # i18n keys -> English default text
    IssueCode.NO_PERSON: "Step into the frame so your whole body is visible.",
    IssueCode.MULTIPLE_PEOPLE: "Only one person should be in the frame.",
    IssueCode.HEAD_OUT_OF_FRAME: "Raise the camera slightly or step back: your head is outside the frame.",
    IssueCode.FEET_OUT_OF_FRAME: "Your feet are outside the frame. Please move slightly backward.",
    IssueCode.TOO_CLOSE: "Please move slightly backward.",
    IssueCode.TOO_FAR: "Please move a little closer to the camera.",
    IssueCode.LOW_LIGHT: "Lighting is insufficient. Turn on more lights or face a window.",
    IssueCode.OVEREXPOSED: "The image is too bright. Avoid strong light behind or directly on you.",
    IssueCode.MOTION_BLUR: "Please remain stationary or rotate more slowly.",
    IssueCode.OCCLUDED_LANDMARKS: "Part of your body is hidden. Make sure nothing blocks the camera.",
    IssueCode.ARMS_TOO_CLOSE: "Move your arms slightly away from your body.",
    IssueCode.ARMS_TOO_HIGH: "Lower your arms: hold them slightly away from your sides, not straight out.",
    IssueCode.CAMERA_MOVED: "The camera moved. Place the phone on a stable surface and restart.",
    IssueCode.DISTANCE_CHANGED: "Stay on the same spot while you turn.",
    IssueCode.TRACKING_UNSTABLE: ("The body could not be tracked reliably. Stand alone in front of a plain wall, "
                                  "in clothing that contrasts with it."),
    IssueCode.LOOSE_LOWER_GARMENT: ("Your skirt, robe or loose trousers hide the shape of your hips and legs, so "
                                    "those measurements need a tape measure. Lengths can still be measured. "
                                    "In trousers, stand with your feet slightly apart."),
    IssueCode.INSUFFICIENT_VIEWS: "Turn slowly through a full circle so front, sides and back are captured.",
    IssueCode.MISSING_CALIBRATION: "Your scan requires calibration: enter your height or place the calibration sheet.",
    IssueCode.NOT_ASSESSED: "This check is not available yet.",
}


@dataclass(frozen=True)
class Issue:
    code: IssueCode
    severity: Severity
    detail: str = ""

    @property
    def guidance(self) -> str:
        return GUIDANCE[self.code]


@dataclass
class QualityReport:
    issues: list[Issue] = field(default_factory=list)
    thresholds_version: str = THRESHOLDS_VERSION

    @property
    def blocking(self) -> bool:
        return any(i.severity == Severity.BLOCKING for i in self.issues)

    @property
    def status(self) -> str:
        if self.blocking:
            return "fail"
        return "pass_with_warnings" if self.issues else "pass"

    def add(self, code: IssueCode, severity: Severity, detail: str = "") -> None:
        self.issues.append(Issue(code, severity, detail))


ESSENTIAL = ["left_shoulder", "right_shoulder", "left_hip", "right_hip", "left_knee", "right_knee",
             "left_ankle", "right_ankle"]


def _angle_deg(a: np.ndarray, b: np.ndarray) -> float:
    c = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def body_extent(obs: PoseObservation) -> tuple[float, float]:
    """(top, bottom) of the body in normalised image y. Uses the mask when present."""
    if obs.mask is not None and (obs.mask > 0.5).any():
        rows = np.where((obs.mask > 0.5).any(axis=1))[0]
        h = obs.mask.shape[0]
        return rows[0] / h, (rows[-1] + 1) / h
    ys = obs.image_xyv[:, 1]
    # Landmarks underestimate the head top; ears->eye distance is a rough head-top offset.
    top = float(ys.min() - 0.5 * abs(obs.xy("nose")[1] - (obs.xy("left_shoulder")[1] + obs.xy("right_shoulder")[1]) / 2))
    return top, float(ys.max())


def assess_frame(metrics: FrameMetrics, poses: FramePoses, frontal: bool = True) -> QualityReport:
    """Per-frame checks. ``frontal`` enables checks only meaningful when the body faces the camera."""
    T = THRESHOLDS
    r = QualityReport()
    if metrics.mean_luma < T["min_mean_luma"] or metrics.dark_fraction > T["max_dark_fraction"]:
        r.add(IssueCode.LOW_LIGHT, Severity.BLOCKING, f"mean luma {metrics.mean_luma:.0f}")
    if metrics.mean_luma > T["max_mean_luma"] or metrics.bright_fraction > T["max_bright_fraction"]:
        r.add(IssueCode.OVEREXPOSED, Severity.BLOCKING, f"bright fraction {metrics.bright_fraction:.2f}")
    if metrics.sharpness < T["min_sharpness"]:
        r.add(IssueCode.MOTION_BLUR, Severity.BLOCKING, f"sharpness {metrics.sharpness:.0f}")

    if not poses.people:
        r.add(IssueCode.NO_PERSON, Severity.BLOCKING)
        return r
    if len(poses.people) > 1:
        r.add(IssueCode.MULTIPLE_PEOPLE, Severity.BLOCKING, f"{len(poses.people)} people")
    obs = poses.people[0]

    top, bottom = body_extent(obs)
    m = T["frame_margin"]
    if top < m:
        r.add(IssueCode.HEAD_OUT_OF_FRAME, Severity.BLOCKING)
    if bottom > 1 - m:
        r.add(IssueCode.FEET_OUT_OF_FRAME, Severity.BLOCKING)
    frac = bottom - top
    if top >= m and bottom <= 1 - m:
        if frac > T["max_body_height_fraction"]:
            r.add(IssueCode.TOO_CLOSE, Severity.WARNING, f"body fills {frac:.0%}")
        elif frac < T["min_body_height_fraction"]:
            r.add(IssueCode.TOO_FAR, Severity.WARNING, f"body fills {frac:.0%}")

    hidden = [n for n in ESSENTIAL if obs.vis(n) < T["min_landmark_visibility"]]
    if frontal and hidden:
        r.add(IssueCode.OCCLUDED_LANDMARKS, Severity.BLOCKING, ", ".join(hidden))

    if frontal:
        for s in ("left", "right"):
            upper = obs.xy(f"{s}_elbow") - obs.xy(f"{s}_shoulder")
            trunk = obs.xy(f"{s}_hip") - obs.xy(f"{s}_shoulder")
            # correct for image aspect: normalised coords are anisotropic
            sx = poses.width / poses.height
            upper = upper * np.array([sx, 1.0])
            trunk = trunk * np.array([sx, 1.0])
            ang = _angle_deg(upper, trunk)
            if ang < T["min_arm_abduction_deg"]:
                r.add(IssueCode.ARMS_TOO_CLOSE, Severity.WARNING, s)
            elif ang > T["max_arm_abduction_deg"]:
                r.add(IssueCode.ARMS_TOO_HIGH, Severity.WARNING, s)
    return r


def sustained_drift(drifts: list[float]) -> float | None:
    """Largest drift held for two consecutive samples.

    A camera that really moved stays displaced; a single-sample spike is
    registration noise (e.g. a turning body or its shadow not fully masked).
    With fewer than three samples there is no basis for smoothing, so the raw
    maximum is used (fail-closed).
    """
    if not drifts:
        return None
    if len(drifts) < 3:
        return max(drifts)
    return max(min(a, b) for a, b in zip(drifts, drifts[1:]))


def assess_capture(
    frame_reports: list[QualityReport],
    orientation_bins: list[str],
    camera_shifts_px: list[float],
    body_pixel_heights: list[float],
    has_calibration: bool,
    self_rotation: bool = True,
    camera_drift_frac: list[float | None] | None = None,
    lower_merged_knee: list[bool] | None = None,
    lower_merged_shin: list[bool] | None = None,
    tracking_lost: list[bool] | None = None,
) -> QualityReport:
    """Whole-capture checks: view coverage, camera stability, distance consistency, calibration."""
    T = THRESHOLDS
    r = QualityReport()
    missing = REQUIRED_BINS - set(orientation_bins)
    usable = sum(1 for fr in frame_reports if not fr.blocking)
    if missing:
        r.add(IssueCode.INSUFFICIENT_VIEWS, Severity.BLOCKING, "missing " + ", ".join(sorted(missing)))
    if usable == 0:
        r.add(IssueCode.NO_PERSON, Severity.BLOCKING, "no usable frames")
    if frame_reports:
        counts: dict[IssueCode, int] = {}
        for fr in frame_reports:
            for code in {i.code for i in fr.issues}:
                counts[code] = counts.get(code, 0) + 1
        for code, n in counts.items():
            share = n / len(frame_reports)
            if share >= T["frequent_frame_issue_share"] and code not in (IssueCode.NO_PERSON, IssueCode.MULTIPLE_PEOPLE):
                r.add(code, Severity.WARNING, f"in {share:.0%} of frames")
    if self_rotation and camera_drift_frac is not None:
        known = [d for d in camera_drift_frac if d is not None]
        drift = sustained_drift(known)
        if drift is not None and drift > T["max_camera_drift_frac"]:
            if not any(i.code == IssueCode.CAMERA_MOVED for i in r.issues):
                r.add(IssueCode.CAMERA_MOVED, Severity.BLOCKING,
                      f"camera drifted {100 * drift:.1f}% of frame height from its starting position")
        if len(known) < 0.8 * len(camera_drift_frac):
            r.add(IssueCode.NOT_ASSESSED, Severity.WARNING, "camera drift: too little background texture in some frames")
    if (self_rotation and camera_shifts_px and max(camera_shifts_px) > T["max_camera_shift_px"]
            and not any(i.code == IssueCode.CAMERA_MOVED for i in r.issues)):
        r.add(IssueCode.CAMERA_MOVED, Severity.BLOCKING, f"max shift {max(camera_shifts_px):.1f}px")
    if len(body_pixel_heights) >= 2:
        h = np.asarray(body_pixel_heights, float)
        # Body pixel height varies with yaw only slightly (standing height is view-invariant
        # up to perspective), so a large spread indicates the person moved toward/away.
        spread = (np.percentile(h, 95) - np.percentile(h, 5)) / np.median(h)
        if spread > T["max_scale_change"]:
            r.add(IssueCode.DISTANCE_CHANGED, Severity.BLOCKING, f"height spread {spread:.1%}")
    if tracking_lost:
        share = sum(tracking_lost) / len(tracking_lost)
        if share > T["max_tracking_loss_share"]:
            r.add(IssueCode.TRACKING_UNSTABLE, Severity.BLOCKING,
                  f"no person or several people detected in {share:.0%} of frames")
    knee, shin = lower_merged_knee, lower_merged_shin
    if knee is None:
        r.add(IssueCode.NOT_ASSESSED, Severity.WARNING, "loose lower garment check")
    elif len(knee) < T["min_frontal_frames_for_garment_check"]:
        r.add(IssueCode.NOT_ASSESSED, Severity.WARNING, "loose lower garment check: too few front or back views")
    else:
        hidden: tuple[str, ...] = ()
        if sum(knee) / len(knee) >= T["max_loose_lower_share"]:
            hidden += KNEE_LEVEL_AFFECTED
        if shin and sum(shin) / len(shin) >= T["max_loose_lower_share"]:
            hidden += SHIN_LEVEL_AFFECTED
        if hidden:
            # A warning, not a block: lengths stay measurable; the hidden girths are
            # forced to manual entry by measurement gating (see manual_required_measurements).
            r.add(IssueCode.LOOSE_LOWER_GARMENT, Severity.WARNING, "manual: " + ", ".join(hidden))
    if not has_calibration:
        r.add(IssueCode.MISSING_CALIBRATION, Severity.BLOCKING)
    # Checks we do not implement yet are reported, not silently passed.
    r.add(IssueCode.NOT_ASSESSED, Severity.WARNING, "shadow detection, loose upper garment detection")
    return r


def manual_required_measurements(report: QualityReport) -> set[str]:
    """Measurement ids (without side suffix) that must be taken by hand because of capture conditions."""
    out: set[str] = set()
    for i in report.issues:
        if i.code == IssueCode.LOOSE_LOWER_GARMENT and i.detail.startswith("manual: "):
            out.update(x.strip() for x in i.detail.removeprefix("manual: ").split(","))
    return out

"""Physical scale estimation and the calibration quality grade.

A reconstruction (or a set of metric landmarks) is produced in arbitrary model
units. Absolute measurements need a factor ``cm_per_unit``. This module turns
calibration evidence into such a factor *with an explicit relative uncertainty*,
combines independent sources, detects disagreement between them, and grades the
result.

The default uncertainties below are ASSUMPTIONS taken from the engineering plan,
not validated values. They are declared in one place so that the validation study
(docs/VALIDATION_PROTOCOL.md) can replace them with measured ones.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum


class CalibrationSource(str, Enum):
    KNOWN_HEIGHT_SELF_REPORTED = "known_height_self_reported"
    KNOWN_HEIGHT_VERIFIED = "known_height_verified"
    CHARUCO_GROUND_PLANE = "charuco_ground_plane"
    NATIVE_DEPTH = "native_depth"
    TAPE_MEASUREMENT = "tape_measurement"


class CalibrationGrade(str, Enum):
    A = "A"  # independent, verified metric evidence; tight
    B = "B"
    C = "C"  # usable only for review-required output
    INSUFFICIENT = "insufficient"  # no absolute measurements may be produced


# ---- Assumed 1-sigma errors of the *reference value itself* (cm). Replace with validation data.
ASSUMED_SIGMA_CM = {
    CalibrationSource.KNOWN_HEIGHT_SELF_REPORTED: 1.5,
    CalibrationSource.KNOWN_HEIGHT_VERIFIED: 0.5,
    CalibrationSource.TAPE_MEASUREMENT: 0.5,
}

# Grade thresholds on combined relative 1-sigma scale uncertainty.
GRADE_THRESHOLDS = ((CalibrationGrade.A, 0.003), (CalibrationGrade.B, 0.006), (CalibrationGrade.C, 0.015))

# Sources that on their own are not independently verified.
UNVERIFIED_SOURCES = {CalibrationSource.KNOWN_HEIGHT_SELF_REPORTED}


@dataclass(frozen=True)
class ScaleEstimate:
    cm_per_unit: float
    rel_sigma: float  # 1-sigma relative uncertainty of cm_per_unit
    source: CalibrationSource
    assumptions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not (self.cm_per_unit > 0 and math.isfinite(self.cm_per_unit)):
            raise ValueError("cm_per_unit must be positive and finite")
        if not (self.rel_sigma > 0 and math.isfinite(self.rel_sigma)):
            raise ValueError("rel_sigma must be positive and finite")


def scale_from_reference(
    reference_cm: float,
    model_value_units: float,
    source: CalibrationSource,
    model_rel_sigma: float,
    reference_sigma_cm: float | None = None,
) -> ScaleEstimate:
    """Scale from one known physical length matched to the same length in the model.

    ``model_rel_sigma`` is the relative uncertainty of locating that length in the
    model (e.g. vertex/floor detection for stature). It must be supplied by the
    caller; there is no default because it depends on the reconstruction stage.
    """
    if reference_cm <= 0 or model_value_units <= 0:
        raise ValueError("lengths must be positive")
    if source == CalibrationSource.KNOWN_HEIGHT_SELF_REPORTED and not (90.0 <= reference_cm <= 250.0):
        raise ValueError("reported adult height outside plausible range 90-250 cm")
    sigma = reference_sigma_cm if reference_sigma_cm is not None else ASSUMED_SIGMA_CM.get(source)
    if sigma is None:
        raise ValueError(f"no reference sigma for source {source}")
    rel = math.hypot(sigma / reference_cm, model_rel_sigma)
    assumptions = []
    if reference_sigma_cm is None:
        assumptions.append(f"reference sigma {sigma} cm is an engineering assumption, not validated")
    if source in UNVERIFIED_SOURCES:
        assumptions.append("reference value is self-reported and not independently verified")
    return ScaleEstimate(reference_cm / model_value_units, rel, source, tuple(assumptions))


@dataclass(frozen=True)
class CalibrationResult:
    grade: CalibrationGrade
    cm_per_unit: float | None
    rel_sigma: float | None
    sources: tuple[CalibrationSource, ...]
    consistent: bool
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def allows_absolute_measurements(self) -> bool:
        return self.grade != CalibrationGrade.INSUFFICIENT


def combine(estimates: list[ScaleEstimate], consistency_z: float = 3.0) -> CalibrationResult:
    """Inverse-variance combination of independent scale estimates, with a consistency check.

    If any pair disagrees by more than ``consistency_z`` combined sigmas, the result is
    graded INSUFFICIENT: conflicting evidence must be resolved, not averaged away.
    """
    if not estimates:
        return CalibrationResult(CalibrationGrade.INSUFFICIENT, None, None, (), True,
                                 ("no calibration information supplied",))
    reasons: list[str] = []
    # Work in log-scale so relative sigmas are additive-variance compatible.
    logs = [(math.log(e.cm_per_unit), e.rel_sigma) for e in estimates]
    consistent = True
    for i in range(len(logs)):
        for j in range(i + 1, len(logs)):
            diff = abs(logs[i][0] - logs[j][0])
            s = math.hypot(logs[i][1], logs[j][1])
            if diff > consistency_z * s:
                consistent = False
                reasons.append(
                    f"{estimates[i].source.value} and {estimates[j].source.value} disagree by "
                    f"{100 * (math.exp(diff) - 1):.2f}% (> {consistency_z} sigma)"
                )
    w = [1.0 / s**2 for _, s in logs]
    mean_log = sum(wi * li for wi, (li, _) in zip(w, logs)) / sum(w)
    rel = math.sqrt(1.0 / sum(w))
    sources = tuple(e.source for e in estimates)

    if not consistent:
        return CalibrationResult(CalibrationGrade.INSUFFICIENT, None, None, sources, False, tuple(reasons))

    grade = CalibrationGrade.INSUFFICIENT
    for g, thr in GRADE_THRESHOLDS:
        if rel <= thr:
            grade = g
            break
    if grade == CalibrationGrade.INSUFFICIENT:
        reasons.append(f"combined scale uncertainty {100 * rel:.2f}% exceeds {100 * GRADE_THRESHOLDS[-1][1]:.1f}%")
    if all(s in UNVERIFIED_SOURCES for s in sources) and grade in (CalibrationGrade.A, CalibrationGrade.B):
        grade = CalibrationGrade.C
        reasons.append("only self-reported calibration: capped at grade C")
    for e in estimates:
        reasons.extend(e.assumptions)
    return CalibrationResult(grade, math.exp(mean_log), rel, sources, True, tuple(reasons))

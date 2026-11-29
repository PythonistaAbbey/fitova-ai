"""Measurement result model and the operational status rules (docs/PRD.md §7).

Production-ready status is only reachable when a passing validation record exists
for the exact (definition id, definition version, engine/model version,
calibration source). Until the validation study runs, nothing is production-ready.
Uncertainty is reported only from validation data; it is never invented.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict

from .calibration import CalibrationGrade, CalibrationResult, CalibrationSource
from .registry import MeasurementDefinition


class Status(str, Enum):
    PRODUCTION_READY = "production_ready"
    REVIEW_REQUIRED = "review_required"
    RESCAN_OR_MANUAL = "rescan_or_manual_required"


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    TAILOR_CONFIRMED = "tailor_confirmed"
    TAILOR_CORRECTED = "tailor_corrected"
    MANUAL_ENTRY = "manual_entry"


class ValidationRecord(BaseModel):
    """Outcome of the validation protocol for one definition under one engine version."""

    model_config = ConfigDict(frozen=True)
    definition_key: str  # e.g. "chest_circ@v1"
    model_version: str
    calibration_sources: tuple[CalibrationSource, ...]
    n_participants: int
    mae_cm: float
    loa_low_cm: float
    loa_high_cm: float
    passed_acceptance: bool
    report_ref: str


class MeasurementResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    definition_id: str
    definition_version: int
    value: float | None
    unit: str
    method: str
    status: Status
    status_reasons: tuple[str, ...]
    uncertainty_95_cm: tuple[float, float] | None  # validated limits of agreement only
    uncertainty_basis: str
    calibration_grade: CalibrationGrade
    calibration_sources: tuple[CalibrationSource, ...]
    scan_quality_status: str
    model_version: str
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    is_demonstration_data: bool = False


def classify(
    definition: MeasurementDefinition,
    value: float | None,
    calibration: CalibrationResult,
    scan_quality_status: str,
    model_version: str,
    validation: ValidationRecord | None = None,
    stage_reasons: tuple[str, ...] = (),
    is_demonstration_data: bool = False,
    manual_required: frozenset[str] | set[str] = frozenset(),
) -> MeasurementResult:
    """``manual_required`` holds base ids (side suffix stripped) that capture conditions hide,
    e.g. from ``quality.manual_required_measurements`` when a loose lower garment was detected."""
    reasons: list[str] = list(stage_reasons)
    status = Status.REVIEW_REQUIRED

    if definition.feasibility == "tier_3_manual_first":
        status, value = Status.RESCAN_OR_MANUAL, None
        reasons.append("definition requires manual measurement or a specialised capture")
    base_id = definition.id.removesuffix("_left").removesuffix("_right")
    if base_id in manual_required and status != Status.RESCAN_OR_MANUAL:
        status, value = Status.RESCAN_OR_MANUAL, None
        reasons.append("hidden by clothing in this capture: take this measurement with a tape")
    if value is None and status != Status.RESCAN_OR_MANUAL:
        status = Status.RESCAN_OR_MANUAL
        reasons.append("engine could not estimate this measurement")
    if definition.unit == "cm" and not calibration.allows_absolute_measurements:
        status, value = Status.RESCAN_OR_MANUAL, None
        reasons.append("insufficient scale calibration for absolute measurements")
    if scan_quality_status == "fail":
        status, value = Status.RESCAN_OR_MANUAL, None
        reasons.append("scan failed quality requirements")

    uncertainty = None
    basis = "not validated: no uncertainty claim is made"
    valid_match = (
        validation is not None
        and validation.definition_key == definition.key
        and validation.model_version == model_version
    )
    if valid_match:
        uncertainty = (validation.loa_low_cm, validation.loa_high_cm)
        basis = f"95% limits of agreement from {validation.report_ref} (n={validation.n_participants})"

    if status == Status.REVIEW_REQUIRED:
        promotable = (
            valid_match
            and validation.passed_acceptance
            and set(calibration.sources) <= set(validation.calibration_sources)
            and calibration.grade in (CalibrationGrade.A, CalibrationGrade.B)
            and scan_quality_status == "pass"
            and not is_demonstration_data
        )
        if promotable:
            status = Status.PRODUCTION_READY
        else:
            if not valid_match:
                reasons.append("no validation record for this definition and model version")
            elif not validation.passed_acceptance:
                reasons.append("validation did not meet acceptance criteria")
            if calibration.grade == CalibrationGrade.C:
                reasons.append("calibration grade C")
            if scan_quality_status != "pass":
                reasons.append(f"scan quality: {scan_quality_status}")
    if is_demonstration_data:
        reasons.append("DEMONSTRATION DATA: not a real measurement")

    return MeasurementResult(
        definition_id=definition.id, definition_version=definition.version, value=value,
        unit=definition.unit, method=definition.method, status=status, status_reasons=tuple(reasons),
        uncertainty_95_cm=uncertainty, uncertainty_basis=basis, calibration_grade=calibration.grade,
        calibration_sources=calibration.sources, scan_quality_status=scan_quality_status,
        model_version=model_version, is_demonstration_data=is_demonstration_data,
    )


# Provisional repeat-scan tolerances (cm) until validated repeatability coefficients exist.
PROVISIONAL_REPEAT_TOLERANCE_CM = {"circumference": 2.0, "linear": 1.0, "surface_length": 1.0}


def compare_repeat_scans(a: dict[str, float], b: dict[str, float], kinds: dict[str, str],
                         repeatability_cm: dict[str, float] | None = None) -> dict[str, dict]:
    """Flag measurements whose difference between two scans exceeds the repeatability limit.

    ``repeatability_cm`` (validated repeatability coefficient per id) overrides the
    provisional tolerance when available.
    """
    out = {}
    for mid in sorted(set(a) & set(b)):
        tol = (repeatability_cm or {}).get(mid)
        basis = "validated repeatability coefficient"
        if tol is None:
            tol = PROVISIONAL_REPEAT_TOLERANCE_CM.get(kinds.get(mid, ""), 1.0)
            basis = "provisional tolerance"
        diff = b[mid] - a[mid]
        out[mid] = {"difference": diff, "tolerance": tol, "basis": basis, "requires_verification": abs(diff) > tol}
    return out

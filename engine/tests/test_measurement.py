from fitova_engine.calibration import CalibrationGrade, CalibrationResult, CalibrationSource as S
from fitova_engine.measurement import Status, ValidationRecord, classify, compare_repeat_scans
from fitova_engine.registry import load_registry

REG = load_registry()
GOOD_CAL = CalibrationResult(CalibrationGrade.A, 1.0, 0.002, (S.KNOWN_HEIGHT_VERIFIED, S.TAPE_MEASUREMENT), True)
NO_CAL = CalibrationResult(CalibrationGrade.INSUFFICIENT, None, None, (), True)


def passing_record(defn, model="eng-0.1.0"):
    return ValidationRecord(definition_key=defn.key, model_version=model,
                            calibration_sources=(S.KNOWN_HEIGHT_VERIFIED, S.TAPE_MEASUREMENT),
                            n_participants=40, mae_cm=1.1, loa_low_cm=-2.6, loa_high_cm=2.4,
                            passed_acceptance=True, report_ref="VAL-2027-01")


def test_without_validation_nothing_is_production_ready():
    r = classify(REG.get("chest_circ"), 98.2, GOOD_CAL, "pass", "eng-0.1.0")
    assert r.status == Status.REVIEW_REQUIRED
    assert r.uncertainty_95_cm is None and "not validated" in r.uncertainty_basis


def test_validated_measurement_can_be_production_ready_with_loa():
    d = REG.get("chest_circ")
    r = classify(d, 98.2, GOOD_CAL, "pass", "eng-0.1.0", passing_record(d))
    assert r.status == Status.PRODUCTION_READY and r.uncertainty_95_cm == (-2.6, 2.4)


def test_validation_for_other_model_version_does_not_count():
    d = REG.get("chest_circ")
    r = classify(d, 98.2, GOOD_CAL, "pass", "eng-0.2.0", passing_record(d, "eng-0.1.0"))
    assert r.status == Status.REVIEW_REQUIRED and r.uncertainty_95_cm is None


def test_insufficient_calibration_suppresses_absolute_value():
    r = classify(REG.get("chest_circ"), 98.2, NO_CAL, "pass", "eng-0.1.0")
    assert r.status == Status.RESCAN_OR_MANUAL and r.value is None


def test_manual_first_definitions_never_emit_a_value():
    r = classify(REG.get("front_rise"), 30.0, GOOD_CAL, "pass", "eng-0.1.0")
    assert r.status == Status.RESCAN_OR_MANUAL and r.value is None


def test_failed_scan_and_demo_data():
    d = REG.get("chest_circ")
    assert classify(d, 98.2, GOOD_CAL, "fail", "eng-0.1.0").value is None
    demo = classify(d, 98.2, GOOD_CAL, "pass", "eng-0.1.0", passing_record(d), is_demonstration_data=True)
    assert demo.status != Status.PRODUCTION_READY and demo.is_demonstration_data
    assert any("DEMONSTRATION" in x for x in demo.status_reasons)


def test_repeat_scan_comparison_flags_material_differences():
    out = compare_repeat_scans({"chest_circ": 98.0, "inseam": 80.0}, {"chest_circ": 101.0, "inseam": 80.4},
                               {"chest_circ": "circumference", "inseam": "linear"})
    assert out["chest_circ"]["requires_verification"] and not out["inseam"]["requires_verification"]
    out2 = compare_repeat_scans({"inseam": 80.0}, {"inseam": 80.4}, {"inseam": "linear"}, {"inseam": 0.3})
    assert out2["inseam"]["requires_verification"] and out2["inseam"]["basis"].startswith("validated")


def test_measurement_hidden_by_clothing_is_suppressed_even_if_validated():
    d = REG.get("calf_circ_left")
    r = classify(d, 36.0, GOOD_CAL, "pass", "eng-0.1.0", passing_record(d), manual_required={"calf_circ"})
    assert r.status == Status.RESCAN_OR_MANUAL and r.value is None
    assert any("tape" in x for x in r.status_reasons)
    s = REG.get("stature")
    assert classify(s, 170.0, GOOD_CAL, "pass", "eng-0.1.0", passing_record(s),
                    manual_required={"calf_circ"}).status == Status.PRODUCTION_READY

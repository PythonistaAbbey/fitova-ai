import numpy as np
import pytest

from fitova_engine.validation import agreement, by_subgroup, failure_rate, icc, repeatability_coefficient, tem

# Shrout & Fleiss (1979), Table 2: 6 targets x 4 judges
SF = np.array([[9, 2, 5, 8], [6, 1, 3, 2], [8, 4, 6, 8], [7, 1, 2, 6], [10, 5, 6, 9], [6, 2, 4, 7]])


def test_icc_reproduces_shrout_fleiss():
    r = icc(SF)
    assert r["icc1_1"] == pytest.approx(0.17, abs=0.005)
    assert r["icc2_1"] == pytest.approx(0.29, abs=0.005)
    assert r["icc3_1"] == pytest.approx(0.71, abs=0.005)


def test_agreement_known_values():
    ref = np.array([80.0, 90.0, 100.0, 110.0, 120.0])
    ai = ref + np.array([1.0, -1.0, 2.0, 0.0, -2.0]) + 0.5
    a = agreement(ai, ref, tolerance_cm=1.5)
    assert a.mean_signed_error == pytest.approx(0.5)
    assert a.sd_error == pytest.approx(np.std([1, -1, 2, 0, -2], ddof=1))
    assert a.mae == pytest.approx(np.mean(np.abs([1.5, -0.5, 2.5, 0.5, -1.5])))
    assert a.loa_low == pytest.approx(0.5 - 1.96 * a.sd_error)
    assert a.loa_low_ci95[0] < a.loa_low < a.loa_low_ci95[1]
    assert a.pct_within_tolerance == pytest.approx(80.0)


def test_tem_and_repeatability():
    t1 = np.array([100.0, 90.0, 80.0])
    t2 = np.array([101.0, 89.0, 80.0])
    abs_tem, rel = tem(t1, t2)
    assert abs_tem == pytest.approx(np.sqrt(2 / 6))
    assert rel == pytest.approx(100 * abs_tem / 90.0)
    assert repeatability_coefficient(t1, t2) == pytest.approx(1.96 * np.sqrt(2) * abs_tem)


def test_failure_rate_and_subgroups():
    assert failure_rate([1.0, None, float("nan"), 2.0]) == 0.5
    rng = np.random.default_rng(0)
    ref = rng.normal(100, 10, 30)
    ai = ref + rng.normal(0, 1, 30)
    g = ["a"] * 25 + ["b"] * 5 + []
    out = by_subgroup(ai, ref, g[:30], min_n=6)
    assert out["a"].n == 25 and isinstance(out["b"], str)

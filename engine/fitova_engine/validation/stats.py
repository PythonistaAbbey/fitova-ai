"""Agreement and reliability statistics for the validation protocol (docs/VALIDATION_PROTOCOL.md §8).

Conventions: ``ai`` and ``ref`` are paired arrays in cm; error = ai - ref.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy import stats as sps


@dataclass(frozen=True)
class Agreement:
    n: int
    mean_signed_error: float
    sd_error: float
    mae: float
    median_ae: float
    rmse: float
    loa_low: float
    loa_high: float
    loa_low_ci95: tuple[float, float]
    loa_high_ci95: tuple[float, float]
    proportional_bias_slope: float
    proportional_bias_p: float
    pct_within_tolerance: float | None

    def as_dict(self) -> dict:
        return asdict(self)


def agreement(ai, ref, tolerance_cm: float | None = None) -> Agreement:
    ai, ref = np.asarray(ai, float), np.asarray(ref, float)
    if ai.shape != ref.shape or ai.ndim != 1 or ai.size < 3:
        raise ValueError("need paired 1-D arrays with n >= 3")
    e = ai - ref
    n = e.size
    bias, sd = float(e.mean()), float(e.std(ddof=1))
    lo, hi = bias - 1.96 * sd, bias + 1.96 * sd
    # Bland & Altman (1999) approximate CI for limits of agreement
    se_loa = sd * np.sqrt(1.0 / n + 1.96**2 / (2 * (n - 1)))
    t = sps.t.ppf(0.975, n - 1)
    mean_pair = (ai + ref) / 2
    reg = sps.linregress(mean_pair, e)
    return Agreement(
        n=n, mean_signed_error=bias, sd_error=sd, mae=float(np.abs(e).mean()),
        median_ae=float(np.median(np.abs(e))), rmse=float(np.sqrt(np.mean(e**2))),
        loa_low=lo, loa_high=hi,
        loa_low_ci95=(float(lo - t * se_loa), float(lo + t * se_loa)),
        loa_high_ci95=(float(hi - t * se_loa), float(hi + t * se_loa)),
        proportional_bias_slope=float(reg.slope), proportional_bias_p=float(reg.pvalue),
        pct_within_tolerance=None if tolerance_cm is None else float(np.mean(np.abs(e) <= tolerance_cm) * 100),
    )


def tem(trial1, trial2) -> tuple[float, float]:
    """Technical error of measurement for two repeated trials: (absolute TEM, relative TEM %)."""
    a, b = np.asarray(trial1, float), np.asarray(trial2, float)
    d = a - b
    t = float(np.sqrt(np.sum(d**2) / (2 * d.size)))
    return t, float(100 * t / np.mean(np.concatenate([a, b])))


def icc(data) -> dict[str, float]:
    """Shrout & Fleiss intraclass correlations from an (n_subjects, k_raters_or_trials) matrix.

    Returns ICC(1,1), ICC(2,1) absolute agreement, ICC(3,1) consistency (single measures).
    """
    Y = np.asarray(data, float)
    n, k = Y.shape
    if n < 2 or k < 2:
        raise ValueError("need >= 2 subjects and >= 2 raters")
    gm = Y.mean()
    ss_rows = k * np.sum((Y.mean(axis=1) - gm) ** 2)
    ss_cols = n * np.sum((Y.mean(axis=0) - gm) ** 2)
    ss_tot = np.sum((Y - gm) ** 2)
    ss_err = ss_tot - ss_rows - ss_cols
    bms = ss_rows / (n - 1)
    jms = ss_cols / (k - 1)
    ems = ss_err / ((n - 1) * (k - 1))
    wms = (ss_cols + ss_err) / (n * (k - 1))
    return {
        "icc1_1": float((bms - wms) / (bms + (k - 1) * wms)),
        "icc2_1": float((bms - ems) / (bms + (k - 1) * ems + k * (jms - ems) / n)),
        "icc3_1": float((bms - ems) / (bms + (k - 1) * ems)),
    }


def repeatability_coefficient(trial1, trial2) -> float:
    """Bland-Altman repeatability coefficient: 1.96 * sqrt(2) * within-subject SD."""
    d = np.asarray(trial1, float) - np.asarray(trial2, float)
    sw = np.sqrt(np.sum(d**2) / (2 * d.size))
    return float(1.96 * np.sqrt(2) * sw)


def failure_rate(values) -> float:
    """Fraction of attempts with no estimate (None / NaN)."""
    v = np.array([np.nan if x is None else x for x in values], float)
    return float(np.isnan(v).mean())


def by_subgroup(ai, ref, groups, min_n: int = 5) -> dict[str, Agreement | str]:
    ai, ref, g = np.asarray(ai, float), np.asarray(ref, float), np.asarray(groups)
    out: dict[str, Agreement | str] = {}
    for key in sorted(set(g.tolist())):
        m = g == key
        out[str(key)] = agreement(ai[m], ref[m]) if m.sum() >= min_n else f"n={int(m.sum())} < {min_n}: not reported"
    return out

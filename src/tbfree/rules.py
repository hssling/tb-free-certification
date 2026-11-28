"""Award rules for India's subnational TB-free certification, as published.

District rule: Jeyashree K et al., BMJ Open 2022;12:e060197, Table 1; thresholds from India TB Report 2023,
Table 2.2. Panchayat rule: TB Mukt Panchayat Handbook (Central TB Division), verification indicators.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

AWARDS = ("none", "bronze", "silver", "gold", "tb_free")
TIERS = ((0.80, "tb_free"), (0.60, "gold"), (0.40, "silver"), (0.20, "bronze"))
VERSIONS = {"handbook": (50.0, 2.0), "alternative": (30.0, 1.0)}  # (exam_min, notif_max) per 1000
_EPS = 1e-9


def district_award(baseline: float, estimates: Sequence[float | None], *,
                   eighty_is_tb_free: bool = True, absolute_cut: float = 44.0) -> str:
    """Award for one district from its modelled 2015 baseline and up to three 2020 incidence estimates."""
    est = [float(e) for e in estimates if e is not None and not np.isnan(e)]
    if len(est) < 2:
        return "none"
    if any(e > 1.10 * baseline + _EPS for e in est):
        return "none"
    if all(e < absolute_cut for e in est):
        return "tb_free"
    declines = sorted(((baseline - e) / baseline for e in est), reverse=True)
    supported = declines[1]  # second-largest of three; smaller of two
    for cut, award in TIERS:
        if supported >= cut - _EPS:
            if award == "tb_free" and not eighty_is_tb_free:
                return "gold"
            return award
    return "none"


def district_parts(baseline: np.ndarray, est: np.ndarray, *, absolute_cut: float = 44.0):
    """Components of the vectorised rule: (gate_none, all_below_cut, supported_decline, supporting_method).
    supporting_method is the column whose estimate gives the supported (second-largest) decline."""
    b = np.asarray(baseline, float)
    e = np.asarray(est, float)
    valid = ~np.isnan(e)
    k = valid.sum(axis=1)
    over = np.where(valid, e > 1.10 * b[:, None] + _EPS, False).any(axis=1)
    below = np.where(valid, e < absolute_cut, True).all(axis=1)
    order = np.argsort(np.where(valid, e, np.inf), axis=1, kind="stable")
    sup_method = order[:, 1]
    sup_est = np.take_along_axis(e, sup_method[:, None], axis=1)[:, 0]
    supported = np.where(k >= 2, (b - sup_est) / b, -np.inf)
    return (k < 2) | over, below, supported, sup_method


def tier_index(supported: np.ndarray, *, eighty_is_tb_free: bool = True) -> np.ndarray:
    tier = sum((np.asarray(supported) >= cut - _EPS).astype(int) for cut, _ in TIERS)
    return np.minimum(tier, 3) if not eighty_is_tb_free else tier


def district_award_vec(baseline: np.ndarray, est: np.ndarray, *, eighty_is_tb_free: bool = True,
                       absolute_cut: float = 44.0) -> np.ndarray:
    """Vectorised district_award: baseline (n,), est (n, 3) with NaN for missing; returns indices into AWARDS."""
    gate_none, below, supported, _ = district_parts(baseline, est, absolute_cut=absolute_cut)
    return np.where(gate_none, 0, np.where(below, 4, tier_index(supported, eighty_is_tb_free=eighty_is_tb_free)))


def panchayat_certified(pops: np.ndarray, exams: np.ndarray, notifs: np.ndarray, *,
                        exam_min: float, notif_max: float, village_share: float = 0.8) -> bool:
    """A village passes when examinations per 1000 >= exam_min and notifications per 1000 <= notif_max;
    the panchayat is certified when the share of passing villages is more than village_share."""
    pops = np.asarray(pops, float)
    passing = (np.asarray(exams) / pops * 1000 >= exam_min - _EPS) & \
              (np.asarray(notifs) / pops * 1000 <= notif_max + _EPS)
    return bool(passing.mean() > village_share + _EPS)

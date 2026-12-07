"""POST HOC (DEVIATIONS.md entry 9, 7 Dec 2026): uncertainty around the empirical estimates.

Not in the frozen analysis plan; added so that every reported estimate carries an interval.
- Bootstrap over districts (rows of the published table resampled with replacement, N_BOOT draws, seed SEED):
  percentile 95% intervals for Spearman's rho and weighted kappa between methods, each method's error SD
  (Grubbs, median-based variances), the share of districts whose single-method tiers differ, and the share
  whose award changes when one method is dropped.
- Wilson score 95% intervals for shares quoted as counts (x of n).
- Monte Carlo standard error of a simulated probability p from n replicates: sqrt(p (1 - p) / n).
"""
from __future__ import annotations

import math

import numpy as np

from .empirical import PAIRS, agreement, fragility, method_sigmas

SEED = 20261207
N_BOOT = 2000
Z = 1.959964


def wilson(x: int, n: int, z: float = Z) -> tuple[float, float]:
    """Wilson score interval for x successes of n."""
    p = x / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def mc_se(p: float, n: int) -> float:
    return math.sqrt(p * (1 - p) / n)


def resample(t: dict, idx: np.ndarray) -> dict:
    return {"district": [t["district"][i] for i in idx], "state": [t["state"][i] for i in idx],
            "baseline": t["baseline"][idx], "est": t["est"][idx]}


def statistics(t: dict) -> dict[str, float]:
    ag, sg, fr = agreement(t), method_sigmas(t), fragility(t)
    out = {}
    for a, b in PAIRS:
        k = f"{a}_vs_{b}"
        out[f"spearman.{k}"] = ag["spearman_decline"][k]
        out[f"kappa.{k}"] = ag["kappa"][k]
    for m in ("indirect", "direct", "drug"):
        out[f"sigma.{m}"] = sg[m]
    out["share_tiers_differ"] = ag["share_tiers_differ"]
    out["changed_any_drop"] = fr["changed_any_drop"]
    return out


def bootstrap(t: dict, n_boot: int = N_BOOT, seed: int = SEED) -> dict[str, dict[str, float]]:
    rng = np.random.default_rng(seed)
    n = len(t["baseline"])
    point = statistics(t)
    draws = {k: [] for k in point}
    for _ in range(n_boot):
        s = statistics(resample(t, rng.integers(0, n, n)))
        for k, v in s.items():
            draws[k].append(v)
    return {k: {"point": point[k], "lo": float(np.nanpercentile(draws[k], 2.5)),
                "hi": float(np.nanpercentile(draws[k], 97.5))} for k in point}

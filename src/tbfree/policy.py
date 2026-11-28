"""Alternative award rules tested in the same simulations (analysis plan, section D)."""
from __future__ import annotations

import math

import numpy as np

from .rules import AWARDS, district_award_vec, district_parts, tier_index
from .sim_district import draw_estimates

Z10 = 1.2815515655446004  # standard normal 90th percentile


def cv_target_cases(*, deff: float, cv: float = 0.10) -> int:
    """Survey cases giving a coefficient of variation <= cv under inverse sampling: m = deff / cv^2."""
    return int(math.ceil(deff / cv ** 2 - 1e-9))


def lower_bound_awards(b_hat, est, sigmas, base_sigma) -> np.ndarray:
    """Tier from the 10th percentile of the supported decline; the increase and below-44 gates stay on point
    estimates. Percentile = 1 - (e_sup / b) * exp(z10 * sqrt(sigma_sup^2 + base_sigma^2)), where e_sup is the
    estimate giving the supported decline and sigma_sup its method's error SD."""
    gate_none, below, supported, sup_method = district_parts(b_hat, est)
    s = np.array([math.sqrt(sigmas[m] ** 2 + base_sigma ** 2) for m in ("indirect", "direct", "drug")])
    lower = 1 - (1 - supported) * np.exp(Z10 * s[sup_method])
    return np.where(gate_none, 0, np.where(below, 4, tier_index(lower)))


def _awards(rule: str, b_hat, est, sigmas, base_sigma):
    if rule == "published":
        return district_award_vec(b_hat, est)
    if rule == "lower_bound":
        return lower_bound_awards(b_hat, est, sigmas, base_sigma)
    raise ValueError(rule)


def district_policy_metrics(rule: str, *, baselines, sigmas, base_sigma, m, deff, q, n_rep, rng) -> dict:
    """P(any award | true decline 10%), P(no award | 30%), P(correct tier, bronze | 30%)."""
    out = {}
    for d, key in ((0.10, "d10"), (0.30, "d30")):
        b_hat, est = draw_estimates(d, baselines=baselines, sigmas=sigmas, base_sigma=base_sigma, m=m, deff=deff,
                                    q=q, n_rep=n_rep, rng=rng)
        idx = _awards(rule, b_hat, est, sigmas, base_sigma)
        if key == "d10":
            out["p_any_award_d10"] = float((idx > 0).mean())
        else:
            out["p_no_award_d30"] = float((idx == 0).mean())
            out["p_correct_tier_d30"] = float((idx == AWARDS.index("bronze")).mean())
    return out

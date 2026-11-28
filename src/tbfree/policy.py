"""Alternative award rules tested in the same simulations (analysis plan, section D)."""
from __future__ import annotations

import math

import numpy as np

from .rules import AWARDS, district_award_vec
from .sim_district import draw_estimates

Z10 = 1.2815515655446004  # standard normal 90th percentile


def cv_target_cases(*, deff: float, cv: float = 0.10) -> int:
    """Survey cases giving a coefficient of variation <= cv under inverse sampling: m = deff / cv^2."""
    return int(math.ceil(deff / cv ** 2 - 1e-9))


def _awards(rule: str, b_hat, est, sigmas, base_sigma):
    if rule == "published":
        return district_award_vec(b_hat, est)
    if rule == "lower_bound":
        # 10th percentile of each decline = decline computed from the 90th percentile of incidence
        s = np.array([math.sqrt(sigmas[m] ** 2 + base_sigma ** 2) for m in ("indirect", "direct", "drug")])
        return district_award_vec(b_hat, est * np.exp(Z10 * s))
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

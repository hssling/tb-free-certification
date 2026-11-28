"""Operating characteristics of the district award rule under measurement error (analysis plan, section B)."""
from __future__ import annotations

import numpy as np
from scipy.special import polygamma

from .rules import AWARDS, district_award_vec

M_GRID = (30, 50, 75, 100, 150, 200, 300)
D_GRID = tuple(round(0.05 * i, 2) for i in range(19))  # 0.00 to 0.90
REF_DESIGN = (30, 2.0, 0.8)  # (m, deff, q) at which the empirical sigmas are calibrated (2020 design)


def sampling_log_var(m: int, deff: float, q: float) -> dict[str, float]:
    """Log-scale sampling variance of the direct (inverse-sampling survey) and indirect (matching) estimates."""
    return {"direct": float(polygamma(1, m / deff)), "indirect": (1 - q) / (m * q)}


def draw_estimates(true_decline: float, *, baselines: np.ndarray, sigmas: dict, base_sigma: float, m: int,
                   deff: float, q: float, n_rep: int, rng: np.random.Generator,
                   ref: tuple[int, float, float] = REF_DESIGN) -> tuple[np.ndarray, np.ndarray]:
    """Return (modelled baseline (n,), estimates (n, 3) in order indirect, direct, drug).
    Non-sampling (extra) error is calibrated once at the reference design so that total error equals the
    empirical sigma there; sampling error then varies with m, deff and q."""
    samp_ref = sampling_log_var(*ref)
    extra = {k: np.sqrt(max(0.0, sigmas[k] ** 2 - samp_ref[k])) for k in ("indirect", "direct")}
    b = rng.choice(np.asarray(baselines, float), n_rep)
    inc = b * (1 - true_decline)
    k = m / deff
    direct = inc * rng.gamma(k, 1 / k, n_rep) * np.exp(rng.normal(0, extra["direct"], n_rep))
    qhat = rng.binomial(m, q, n_rep) / m
    qhat = np.where(qhat == 0, 0.5 / m, qhat)
    indirect = inc * q / qhat * np.exp(rng.normal(0, extra["indirect"], n_rep))
    drug = inc * np.exp(rng.normal(0, sigmas["drug"], n_rep))
    b_hat = b * np.exp(rng.normal(0, base_sigma, n_rep))
    return b_hat, np.column_stack([indirect, direct, drug])


def simulate_awards(true_decline: float, *, baselines: np.ndarray, sigmas: dict, base_sigma: float, m: int,
                    deff: float, q: float, n_rep: int, rng: np.random.Generator,
                    eighty_is_tb_free: bool = True) -> dict[str, float]:
    b_hat, est = draw_estimates(true_decline, baselines=baselines, sigmas=sigmas, base_sigma=base_sigma, m=m,
                                deff=deff, q=q, n_rep=n_rep, rng=rng)
    idx = district_award_vec(b_hat, est, eighty_is_tb_free=eighty_is_tb_free)
    counts = np.bincount(idx, minlength=len(AWARDS))
    return {a: float(c / n_rep) for a, c in zip(AWARDS, counts)}


def cases_needed(*, baselines: np.ndarray, sigma_drug: float, deff: float, q: float, n_rep: int,
                 rng: np.random.Generator, gap: float = 0.10, target: float = 0.10,
                 grid: tuple[int, ...] = M_GRID) -> int | None:
    """Smallest survey case target with P(any award | 20%-gap) <= target and P(no award | 20%+gap) <= target,
    sampling error only (no extra method error, exact baseline); None if no grid value qualifies."""
    for m in grid:
        sig = {"indirect": 0.0, "direct": 0.0, "drug": sigma_drug}
        kw = dict(baselines=baselines, sigmas=sig, base_sigma=0.0, m=m, deff=deff, q=q, n_rep=n_rep, rng=rng)
        p_lo = 1 - simulate_awards(0.20 - gap, **kw)["none"]
        p_hi = simulate_awards(0.20 + gap, **kw)["none"]
        if p_lo <= target and p_hi <= target:
            return m
    return None

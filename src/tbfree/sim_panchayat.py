"""Chance certification of Gram Panchayats under the TB Mukt Panchayat rule (analysis plan, section C)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from .rules import VERSIONS, _EPS

INCIDENCE_GRID = (25.0, 44.0, 100.0, 187.0, 300.0)
EXAM_GRID = (20.0, 30.0, 50.0, 70.0)
DETECT_GRID = (0.5, 0.7, 0.9)


@dataclass(frozen=True)
class VillageModel:
    mu: float              # log-scale mean of village population (lognormal)
    sigma: float           # log-scale SD
    villages_per_gp: float  # mean villages per Gram Panchayat (1 + Poisson(mean - 1))


def fit_village_model(*, mean_pop: float, share_below_500: float, villages: int, gps: int) -> VillageModel:
    """Lognormal with the given mean and share of villages under 500 people (positive root)."""
    z = norm.ppf(share_below_500)
    c = np.log(500) - np.log(mean_pop)
    sigma = z + np.sqrt(z * z - 2 * c)
    return VillageModel(mu=float(np.log(mean_pop) - sigma ** 2 / 2), sigma=float(sigma),
                        villages_per_gp=villages / gps)


def draw_panchayats(vm: VillageModel, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Return (village populations, panchayat index) for n panchayats."""
    k = 1 + rng.poisson(vm.villages_per_gp - 1, n)
    gp = np.repeat(np.arange(n), k)
    pops = np.maximum(1, np.rint(rng.lognormal(vm.mu, vm.sigma, gp.size))).astype(int)
    return pops, gp


def certified_vec(pops: np.ndarray, gp: np.ndarray, exams: np.ndarray, notifs: np.ndarray, *, exam_min: float,
                  notif_max: float, n_gp: int, years: int = 1, process_only: bool = False,
                  village_share: float = 0.8) -> np.ndarray:
    """Vectorised panchayat_certified for many panchayats; notifications may be pooled over `years`."""
    ok = exams / pops * 1000 >= exam_min - _EPS
    if not process_only:
        ok &= notifs / (pops * years) * 1000 <= notif_max + _EPS
    share = np.bincount(gp, ok, minlength=n_gp) / np.bincount(gp, minlength=n_gp)
    return share > village_share + _EPS


def p_certified(incidence: float, *, exam_rate: float, detect: float, version: str, villages: VillageModel,
                n_rep: int, rng: np.random.Generator, years: int = 1, process_only: bool = False) -> float:
    """Probability that a panchayat is certified, given true incidence per 100,000 and programme intensity."""
    exam_min, notif_max = VERSIONS[version]
    pops, gp = draw_panchayats(villages, n_rep, rng)
    notifs = rng.poisson(pops * years * incidence * detect / 1e5)
    exams = rng.poisson(pops * exam_rate / 1000)
    return float(certified_vec(pops, gp, exams, notifs, exam_min=exam_min, notif_max=notif_max, n_gp=n_rep,
                               years=years, process_only=process_only).mean())

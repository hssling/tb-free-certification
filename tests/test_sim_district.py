import numpy as np
import pytest

from tbfree.rules import AWARDS, district_award, district_award_vec
from tbfree.sim_district import cases_needed, simulate_awards

BASE = np.array([100.0, 150, 200, 250, 300, 350])
ZERO = {"indirect": 0.0, "direct": 0.0, "drug": 0.0}


def test_vectorised_rule_equals_scalar():
    rng = np.random.default_rng(1)
    b = rng.uniform(30, 400, 5000)
    e = b[:, None] * rng.uniform(0.05, 1.3, (5000, 3))
    e[rng.random(5000) < 0.1, 2] = np.nan
    e[:7] = [[20, 30, 40], [80, 80, 80], [50, 50, 110], [50, 50, 111], [19, 19, 50], [10, np.nan, np.nan],
             [79, 79, 79]]
    b[:7] = 100
    vec = district_award_vec(b, e)
    sca = np.array([AWARDS.index(district_award(bi, list(ei))) for bi, ei in zip(b, e)])
    assert np.array_equal(vec, sca)


def test_near_exact_measurement_gives_true_tier():
    p = simulate_awards(0.30, baselines=BASE, sigmas=ZERO, base_sigma=0.0, m=10**6, deff=1.0, q=0.8,
                        n_rep=2000, rng=np.random.default_rng(2))
    assert p["bronze"] > 0.99


def test_probabilities_sum_to_one_and_reproducible():
    kw = dict(baselines=BASE, sigmas={"indirect": 0.2, "direct": 0.6, "drug": 0.5}, base_sigma=0.1, m=30,
              deff=2.0, q=0.8, n_rep=3000)
    p1 = simulate_awards(0.25, rng=np.random.default_rng(3), **kw)
    p2 = simulate_awards(0.25, rng=np.random.default_rng(3), **kw)
    assert p1 == p2
    assert set(p1) == set(AWARDS)
    assert sum(p1.values()) == pytest.approx(1.0)


def test_cases_needed_returns_grid_value_or_none():
    m = cases_needed(baselines=BASE, sigma_drug=0.0, deff=1.0, q=0.8, n_rep=2000, rng=np.random.default_rng(4))
    assert m in (30, 50, 75, 100, 150, 200, 300)
    big = cases_needed(baselines=BASE, sigma_drug=2.0, deff=3.0, q=0.8, n_rep=2000, rng=np.random.default_rng(4))
    assert big is None


def test_larger_survey_reduces_direct_error_when_extra_error_fixed():
    from tbfree.sim_district import draw_estimates
    sig = {"indirect": 0.17, "direct": 0.66, "drug": 0.46}
    sds = []
    for m in (30, 300):
        b, e = draw_estimates(0.3, baselines=np.array([200.0]), sigmas=sig, base_sigma=0.0, m=m, deff=2.0, q=0.8,
                              n_rep=200000, rng=np.random.default_rng(10))
        sds.append(np.log(e[:, 1] / 140.0).std())
    assert sds[0] == pytest.approx(0.66, abs=0.01)   # calibrated at the 2020 design
    assert sds[1] < sds[0] - 0.03                    # sampling error shrinks with more cases

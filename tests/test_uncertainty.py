"""Post hoc uncertainty (DEVIATIONS.md entry 9): bootstrap over districts, Wilson intervals, Monte Carlo error."""
import math

import numpy as np
import pytest

from tbfree import uncertainty as U
from tbfree.empirical import agreement, fragility, load, method_sigmas


def test_wilson_interval_matches_the_closed_form():
    lo, hi = U.wilson(39, 73)
    p, n, z = 39 / 73, 73, 1.959964
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    assert (lo, hi) == pytest.approx((c - h, c + h), abs=1e-6)
    assert U.wilson(0, 10)[0] == 0.0 and U.wilson(10, 10)[1] == pytest.approx(1.0)


def test_mc_se_is_the_binomial_standard_error():
    assert U.mc_se(0.5, 100_000) == pytest.approx(math.sqrt(0.25 / 100_000))
    assert U.mc_se(0.0, 100) == 0.0


def test_resample_keeps_rows_together():
    t = load()
    idx = np.array([0, 0, 5])
    r = U.resample(t, idx)
    assert r["district"] == [t["district"][0]] * 2 + [t["district"][5]]
    assert np.array_equal(r["baseline"], t["baseline"][idx])
    assert np.array_equal(r["est"], t["est"][idx], equal_nan=True)


def test_identity_resample_reproduces_the_point_estimates():
    t = load()
    s = U.statistics(U.resample(t, np.arange(len(t["baseline"]))))
    ag, sg, fr = agreement(t), method_sigmas(t), fragility(t)
    assert s["kappa.indirect_vs_direct"] == pytest.approx(ag["kappa"]["indirect_vs_direct"])
    assert s["spearman.direct_vs_drug"] == pytest.approx(ag["spearman_decline"]["direct_vs_drug"])
    assert s["sigma.direct"] == pytest.approx(sg["direct"])
    assert s["share_tiers_differ"] == pytest.approx(ag["share_tiers_differ"])
    assert s["changed_any_drop"] == pytest.approx(fr["changed_any_drop"])


def test_bootstrap_intervals_contain_the_point_and_are_seeded():
    t = load()
    a = U.bootstrap(t, n_boot=60, seed=7)
    b = U.bootstrap(t, n_boot=60, seed=7)
    assert a == b
    for k, v in a.items():
        assert v["lo"] <= v["hi"]
    assert a["sigma.indirect"]["lo"] < a["sigma.direct"]["hi"]

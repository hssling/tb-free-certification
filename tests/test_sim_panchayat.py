import numpy as np
import pytest
from scipy.stats import norm

from tbfree.rules import panchayat_certified
from tbfree.sim_panchayat import (VillageModel, draw_panchayats, fit_village_model, p_certified,
                                  certified_vec)

PLACEHOLDER = VillageModel(mu=np.log(900), sigma=0.82, villages_per_gp=2.5)


def test_fit_village_model_matches_constraints():
    vm = fit_village_model(mean_pop=1395.0, share_below_500=0.33, villages=597_608, gps=268_603)
    assert np.exp(vm.mu + vm.sigma ** 2 / 2) == pytest.approx(1395.0, rel=1e-6)
    assert norm.cdf((np.log(500) - vm.mu) / vm.sigma) == pytest.approx(0.33, abs=1e-6)
    assert vm.villages_per_gp == pytest.approx(597_608 / 268_603)


def test_draw_panchayats_shapes():
    pops, gp = draw_panchayats(PLACEHOLDER, 1000, np.random.default_rng(1))
    assert len(pops) == len(gp)
    assert gp.max() == 999 and np.all(pops >= 1)
    assert np.bincount(gp).mean() == pytest.approx(2.5, abs=0.15)


def test_certified_vec_equals_scalar_rule():
    rng = np.random.default_rng(5)
    pops, gp = draw_panchayats(PLACEHOLDER, 300, rng)
    exams = rng.poisson(pops * 40 / 1000)
    notifs = rng.poisson(pops * 150e-5)
    vec = certified_vec(pops, gp, exams, notifs, exam_min=30.0, notif_max=1.0, n_gp=300)
    sca = [panchayat_certified(pops[gp == g], exams[gp == g], notifs[gp == g], exam_min=30.0, notif_max=1.0)
           for g in range(300)]
    assert np.array_equal(vec, np.array(sca))


def test_no_tb_and_high_testing_almost_always_certified():
    # tiny villages can miss the examination threshold by chance, so certainty is not reached
    for v in ("handbook", "alternative"):
        assert p_certified(0.0, exam_rate=100.0, detect=0.7, version=v, villages=PLACEHOLDER, n_rep=20000,
                           rng=np.random.default_rng(6)) >= 0.99


def test_no_tb_with_large_villages_certified():
    big = VillageModel(mu=np.log(5000), sigma=0.01, villages_per_gp=1.0)
    assert p_certified(0.0, exam_rate=100.0, detect=0.7, version="alternative", villages=big, n_rep=2000,
                       rng=np.random.default_rng(6)) == 1.0


def test_better_detection_lowers_certification():
    kw = dict(exam_rate=50.0, version="alternative", villages=PLACEHOLDER, n_rep=20000)
    lo = p_certified(187.0, detect=0.9, rng=np.random.default_rng(7), **kw)
    hi = p_certified(187.0, detect=0.5, rng=np.random.default_rng(7), **kw)
    assert lo < hi


def test_pooled_rule_not_worse_at_low_incidence():
    kw = dict(exam_rate=50.0, detect=0.7, version="alternative", villages=PLACEHOLDER, n_rep=20000)
    single = p_certified(44.0, rng=np.random.default_rng(8), **kw)
    pooled = p_certified(44.0, rng=np.random.default_rng(8), years=3, **kw)
    assert pooled >= single

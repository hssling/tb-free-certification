import numpy as np

from tbfree.policy import cv_target_cases, district_policy_metrics

BASE = np.array([100.0, 150, 200, 250, 300, 350])
SIG = {"indirect": 0.17, "direct": 0.66, "drug": 0.46}


def test_cv_target_cases():
    assert cv_target_cases(deff=2.0, cv=0.10) == 200
    assert cv_target_cases(deff=1.0, cv=0.10) == 100


def test_lower_bound_rule_cuts_false_awards():
    kw = dict(baselines=BASE, sigmas=SIG, base_sigma=0.10, m=30, deff=2.0, q=0.8, n_rep=20000)
    pub = district_policy_metrics("published", rng=np.random.default_rng(9), **kw)
    lcb = district_policy_metrics("lower_bound", rng=np.random.default_rng(9), **kw)
    assert lcb["p_any_award_d10"] < pub["p_any_award_d10"]
    assert set(pub) == {"p_any_award_d10", "p_no_award_d30", "p_correct_tier_d30"}


def test_lower_bound_keeps_gates_on_point_estimates():
    from tbfree.policy import lower_bound_awards
    from tbfree.rules import AWARDS
    sig = {"indirect": 0.5, "direct": 0.05, "drug": 0.05}
    b = np.array([100.0, 100.0, 100.0])
    est = np.array([[105, 50, 50], [70, 70, 70], [30, 40, 43]], float)
    got = [AWARDS[i] for i in lower_bound_awards(b, est, sig, base_sigma=0.0)]
    # row 0: 105 is not > 110, supported decline from direct/drug (sigma .05) -> 10th pct about 46.7% -> silver
    # row 1: 30% decline with sigma .05 -> about 26% -> bronze; row 2: all below 44 -> tb_free on point estimates
    assert got == ["silver", "bronze", "tb_free"]

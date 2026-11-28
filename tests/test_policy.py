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

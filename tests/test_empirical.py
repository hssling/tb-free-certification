import math

import numpy as np
import pytest

from tbfree.empirical import (METHODS, agreement, fragility, load, method_sigmas, reproduce,
                              weighted_kappa)


def table(est, baseline=None):
    est = np.asarray(est, float)
    n = len(est)
    return {"district": [f"d{i}" for i in range(n)],
            "baseline": np.full(n, 200.0) if baseline is None else np.asarray(baseline, float),
            "est": est}


def test_methods_order():
    assert METHODS == ("indirect", "direct", "drug")


def test_identical_methods_agree_perfectly():
    t = table([[100, 100, 100], [150, 150, 150], [60, 60, 60], [170, 170, 170], [120, 120, 120]])
    s = method_sigmas(t)
    assert all(abs(s[m]) < 1e-12 for m in METHODS)
    a = agreement(t)
    assert a["kappa"]["indirect_vs_direct"] == pytest.approx(1.0)
    assert a["share_tiers_differ"] == 0.0


def test_doubled_method_offsets_bland_altman_mean():
    base = np.array([60, 80, 100, 120, 140.0])
    t = table(np.column_stack([base, 2 * base, base]), baseline=np.full(5, 300.0))
    a = agreement(t)
    assert a["bland_altman"]["indirect_vs_direct"]["mean"] == pytest.approx(-math.log(2))


def test_weighted_kappa_bounds():
    assert weighted_kappa([0, 1, 2, 3], [0, 1, 2, 3]) == pytest.approx(1.0)
    assert weighted_kappa([0, 0, 4, 4], [4, 4, 0, 0]) < 0


def test_fragility_drop_method():
    # supported decline is decided by the 2nd-largest; dropping the largest method changes the award
    t = table([[100, 150, 50]], baseline=[200.0])   # declines 50, 25, 75 -> 2nd largest 50 -> silver
    f = fragility(t)
    assert f["awards_full"] == ["silver"]
    assert f["changed_when_dropped"]["drug"] == 1.0     # remaining 50, 25 -> bronze
    assert f["changed_when_dropped"]["direct"] == 0.0   # remaining 50, 75 -> silver
    assert f["changed_any_drop"] == 1.0


def test_real_data_loads():
    t = load()
    assert len(t["district"]) == 73
    assert np.isnan(t["est"][t["district"].index("Kiphire"), 2])
    r = reproduce(t)
    assert sum(r["counts"]["eighty_tb_free"].values()) == 73

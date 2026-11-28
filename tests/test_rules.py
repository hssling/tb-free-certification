import numpy as np
import pytest

from tbfree.rules import AWARDS, VERSIONS, district_award, panchayat_certified


def test_award_order():
    assert AWARDS == ("none", "bronze", "silver", "gold", "tb_free")


@pytest.mark.parametrize("baseline, est, expected", [
    (100, [79, 79, 79], "bronze"),
    (100, [80, 80, 80], "bronze"),        # exactly 20% decline reaches the tier
    (100, [81, 81, 81], "none"),
    (100, [60, 60, 60], "silver"),        # exactly 40%
    (100, [61, 61, 61], "bronze"),
    (300, [120, 120, 120], "gold"),       # exactly 60%, estimates above 44
    (100, [40, 40, 40], "tb_free"),       # 60% decline but all below 44
    (100, [20, 20, 20], "tb_free"),       # exactly 80% (all below 44 as well)
    (300, [60, 60, 60], "tb_free"),       # exactly 80% decline, estimates above 44
    (300, [61, 61, 61], "gold"),
    (100, [44, 44, 44], "silver"),        # 44 is not below 44; decline 56%
    (100, [80, 80, 10], "bronze"),        # second-largest decline decides
    (100, [50, 50, 111], "none"),         # any estimate > 1.10 x baseline
    (100, [50, 50, 110], "silver"),       # exactly 1.10 x baseline is not "more than"
    (100, [30, 40, 43], "tb_free"),       # all below 44
    (104, [20, 37, 30], "tb_free"),       # Budgam
    (150, [208, 308, None], "none"),      # Kiphire, drug data missing
    (100, [60, 70, None], "bronze"),      # two estimates: smaller decline (30%) decides
    (100, [19, 19, 50], "tb_free"),       # 81% supported decline
    (300, [120, 110, 250], "gold"),       # declines 60, 63.3, 16.7 -> second-largest 60
])
def test_district_award(baseline, est, expected):
    assert district_award(baseline, est) == expected


def test_eighty_as_gold_sensitivity():
    assert district_award(100, [19, 19, 50], eighty_is_tb_free=False) == "gold"


def test_single_estimate_gives_no_award():
    assert district_award(100, [10, None, None]) == "none"


def test_panchayat_versions():
    assert VERSIONS == {"handbook": (50.0, 2.0), "alternative": (30.0, 1.0)}
    pops, exams, notifs = np.array([600]), np.array([40]), np.array([1])
    assert panchayat_certified(pops, exams, notifs, exam_min=50.0, notif_max=2.0)
    assert not panchayat_certified(pops, exams, notifs, exam_min=30.0, notif_max=1.0)


def test_panchayat_needs_more_than_80_percent():
    pops = np.full(5, 1000)
    exams = np.full(5, 60)
    notifs = np.array([0, 0, 0, 0, 5])          # 4 of 5 villages pass = 0.8, not > 0.8
    assert not panchayat_certified(pops, exams, notifs, exam_min=50.0, notif_max=2.0)
    assert panchayat_certified(pops, exams, np.zeros(5, int), exam_min=50.0, notif_max=2.0)


def test_panchayat_exam_threshold_inclusive():
    assert panchayat_certified(np.array([1000]), np.array([30]), np.array([1]), exam_min=30.0, notif_max=1.0)

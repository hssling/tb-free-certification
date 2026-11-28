"""Compute every reported number and write outputs/results.json.

Usage: python -I src/run_all.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tbfree.empirical import CSV, agreement, fragility, load, method_sigmas, reproduce  # noqa: E402
from tbfree.policy import cv_target_cases, district_policy_metrics  # noqa: E402
from tbfree.rules import VERSIONS  # noqa: E402
from tbfree.sim_district import D_GRID, cases_needed, simulate_awards  # noqa: E402
from tbfree.sim_panchayat import (DETECT_GRID, EXAM_GRID, INCIDENCE_GRID, fit_village_model,  # noqa: E402
                                  p_certified)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "results.json"
SEED = 20261128
N_REP = 100_000
MAIN = {"m": 30, "deff": 2.0, "q": 0.8, "base_sigma": 0.10}
CENSUS = {"villages": 597_608, "rural_population": 833_748_852, "share_below_500": 0.33}
GP_TOTALS = {"lgd_mar2025": 268_603, "lgd_jun2025": 255_335}
CERTIFIED_2024 = 46_118


def _r(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: _r(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v) for v in x]
    return x


def fmt_cases(m: int | None, grid_min: int = 30, grid_max: int = 300) -> str:
    """Survey case target as reported: '> 300' if no grid value qualifies, '<= 30' at the grid floor."""
    if m is None:
        return f"> {grid_max}"
    return f"<= {grid_min}" if m == grid_min else str(m)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    rng = np.random.default_rng(SEED)
    t = load()
    sig = method_sigmas(t)
    emp = {"reproduce": reproduce(t), "agreement": agreement(t), "method_sigmas": sig, "fragility": fragility(t)}
    emp["fragility"].pop("awards_full")

    # District simulation grid
    grid = {}
    for bs in (0.0, 0.10, 0.20):
        for deff in (1.0, 2.0, 3.0):
            for q in (0.6, 0.8):
                key = f"base{bs}_deff{deff}_q{q}"
                grid[key] = {str(d): simulate_awards(d, baselines=t["baseline"], sigmas=sig, base_sigma=bs, m=30,
                                                     deff=deff, q=q, n_rep=N_REP, rng=rng) for d in D_GRID}
    need = {}
    for deff in (1.0, 2.0, 3.0):
        for label, sd in (("with_drug_error", sig["drug"]), ("drug_exact", 0.0)):
            need[f"deff{deff}_{label}"] = fmt_cases(cases_needed(baselines=t["baseline"], sigma_drug=sd, deff=deff, q=0.8,
                                                       n_rep=N_REP, rng=rng))
    main_key = f"base{MAIN['base_sigma']}_deff{MAIN['deff']}_q{MAIN['q']}"
    dist = {"grid_m30": grid, "main_key": main_key, "cases_needed": need}

    # Panchayat simulation
    pan = {}
    for gp_label, gps in GP_TOTALS.items():
        vm = fit_village_model(mean_pop=CENSUS["rural_population"] / CENSUS["villages"],
                               share_below_500=CENSUS["share_below_500"], villages=CENSUS["villages"], gps=gps)
        res = {"village_model": {"mu": vm.mu, "sigma": vm.sigma, "villages_per_gp": vm.villages_per_gp},
               "reported_share_2024": CERTIFIED_2024 / gps, "grid": {}}
        for v in VERSIONS:
            for inc in INCIDENCE_GRID:
                for e in EXAM_GRID:
                    for det in DETECT_GRID:
                        res["grid"][f"{v}_inc{inc}_exam{e}_det{det}"] = p_certified(
                            inc, exam_rate=e, detect=det, version=v, villages=vm, n_rep=N_REP, rng=rng)
        pan[gp_label] = res
        if gp_label == "lgd_mar2025":
            main_vm = vm
    g = pan["lgd_mar2025"]["grid"]
    for v in VERSIONS:
        vals = [g[f"{v}_inc187.0_exam{e}_det{d}"] for e in EXAM_GRID for d in DETECT_GRID]
        pan["lgd_mar2025"][f"expected_share_inc187_{v}"] = {"min": min(vals), "max": max(vals)}

    # Alternative rules
    pol = {"district": {}, "panchayat": {}}
    kw = dict(baselines=t["baseline"], sigmas=sig, base_sigma=MAIN["base_sigma"], deff=MAIN["deff"], q=MAIN["q"],
              n_rep=N_REP)
    pol["district"]["published_m30"] = district_policy_metrics("published", m=30, rng=rng, **kw)
    pol["district"]["lower_bound_m30"] = district_policy_metrics("lower_bound", m=30, rng=rng, **kw)
    m_cv = cv_target_cases(deff=MAIN["deff"], cv=0.10)
    pol["district"][f"published_m{m_cv}_cv10"] = district_policy_metrics("published", m=m_cv, rng=rng, **kw)
    for exam in (30.0, 50.0):
        for v in VERSIONS:
            for inc in (187.0, 44.0):
                for label, extra in (("published", {}), ("pooled_3y", {"years": 3}),
                                     ("process_only", {"process_only": True})):
                    key = f"{v}_{label}_inc{inc}" + ("" if exam == 30.0 else f"_exam{exam:.0f}")
                    pol["panchayat"][key] = p_certified(inc, exam_rate=exam, detect=0.7, version=v,
                                                        villages=main_vm, n_rep=N_REP, rng=rng, **extra)

    pd, pp = pol["district"]["published_m30"], pol["panchayat"]
    primary = {
        "P1_share_award_changes_when_one_method_dropped": emp["fragility"]["changed_any_drop"],
        "P2_p_any_award_true_decline_10": pd["p_any_award_d10"],
        "P2_p_no_award_true_decline_30": pd["p_no_award_d30"],
        "P3": {f"{v}_inc{inc}": pp[f"{v}_published_inc{inc}"] for v in VERSIONS for inc in (187.0, 44.0)},
        "note": "P2 and P3 use the same draws as the alternative rules in 'policy' (common random numbers).",
    }
    meta = {"seed": SEED, "n_rep": N_REP, "main_scenario": MAIN, "census": CENSUS, "gp_totals": GP_TOTALS,
            "certified_2024": CERTIFIED_2024, "numpy": np.__version__, "scipy": scipy.__version__,
            "analysis_plan_sha256": _sha(ROOT / "ANALYSIS_PLAN.md"), "table2_csv_sha256": _sha(CSV),
            "jeyashree_xml_sha256": (ROOT / "data_raw" / "jeyashree2022.sha256").read_text().split()[0]}
    return _r({"primary": primary, "empirical": emp, "district_sim": dist, "panchayat_sim": pan, "policy": pol,
               "meta": meta})


def main() -> None:
    OUT.parent.mkdir(exist_ok=True)
    text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
    OUT.write_bytes(text.encode("utf-8"))
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text):,} bytes)")


if __name__ == "__main__":
    main()

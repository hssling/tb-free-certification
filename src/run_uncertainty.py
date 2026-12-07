"""POST HOC (DEVIATIONS.md entry 9): write outputs/uncertainty.json.

Usage: python -I src/run_uncertainty.py
Reads the published district table and outputs/results.json; results.json itself is not changed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tbfree.empirical import load  # noqa: E402
from tbfree.uncertainty import N_BOOT, SEED, bootstrap, mc_se, wilson  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "uncertainty.json"


def _r(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: _r(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v) for v in x]
    return x


def main() -> None:
    t = load()
    res = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    emp = res["empirical"]
    n_rep = res["meta"]["n_rep"]
    n = len(t["baseline"])
    n_c = emp["agreement"]["n_complete"]
    aw = [a for a in emp["reproduce"]["awards"]["eighty_tb_free"].values() if a != "none"]
    x_aw = round(emp["fragility"]["awarded_changed_any_drop"] * len(aw))
    x_drop = emp["fragility"]["n_changed_any_drop"]
    x_diff = round(emp["agreement"]["share_tiers_differ"] * n_c)
    out = {
        "label": "post hoc (DEVIATIONS.md entry 9)",
        "bootstrap": {"n_boot": N_BOOT, "seed": SEED, "unit": "district", "estimates": bootstrap(t)},
        "wilson": {
            "changed_any_drop": {"x": x_drop, "n": n, "ci": wilson(x_drop, n)},
            "awarded_changed_any_drop": {"x": x_aw, "n": len(aw), "ci": wilson(x_aw, len(aw))},
            "share_tiers_differ": {"x": x_diff, "n": n_c, "ci": wilson(x_diff, n_c)},
        },
        "monte_carlo": {"n_rep": n_rep, "max_se": mc_se(0.5, n_rep),
                        "note": "largest possible standard error of a simulated probability (p = 0.5)"},
    }
    OUT.write_bytes((json.dumps(_r(out), indent=1) + "\n").encode("utf-8"))
    print(f"wrote {OUT.relative_to(ROOT)}")
    for k, v in out["bootstrap"]["estimates"].items():
        print(f"  {k}: {v['point']:.3f} ({v['lo']:.3f} to {v['hi']:.3f})")
    for k, v in out["wilson"].items():
        print(f"  {k}: {v['x']}/{v['n']} ({v['ci'][0]:.3f} to {v['ci'][1]:.3f})")
    print(f"  Monte Carlo SE at most {out['monte_carlo']['max_se']:.5f}")


if __name__ == "__main__":
    main()

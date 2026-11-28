import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "results.json"


def run():
    subprocess.run([sys.executable, "-I", str(ROOT / "src" / "run_all.py")], check=True, cwd=ROOT,
                   capture_output=True)
    return OUT.read_bytes()


def test_results_sections_and_byte_identical_rerun():
    first = run()
    second = run()
    assert first == second
    r = json.loads(first)
    assert set(r) == {"primary", "empirical", "district_sim", "panchayat_sim", "policy", "meta"}
    p = r["primary"]
    assert 0 <= p["P1_share_award_changes_when_one_method_dropped"] <= 1
    assert set(p["P3"]) == {"handbook_inc187.0", "handbook_inc44.0", "alternative_inc187.0", "alternative_inc44.0"}
    assert r["meta"]["seed"] == 20261128 and r["meta"]["n_rep"] >= 10000


def test_cases_needed_labels_are_honest():
    from run_all import fmt_cases
    assert fmt_cases(None) == "> 300"
    assert fmt_cases(30) == "<= 30"
    assert fmt_cases(75) == "75"
    r = json.loads(OUT.read_bytes())
    keys = r["district_sim"]["cases_needed"]
    assert all(k.endswith(("_with_drug_error", "_drug_exact")) for k in keys)
    assert all(isinstance(v, str) for v in keys.values())

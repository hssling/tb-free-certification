"""Mutation check: each altered cut-off in rules.py must make at least one test fail.

Usage: python -I tools/mutation_check.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = Path("src/tbfree/rules.py")
MUTANTS = [
    ("bronze cut 0.20 -> 0.25", '(0.20, "bronze")', '(0.25, "bronze")'),
    ("silver cut 0.40 -> 0.45", '(0.40, "silver")', '(0.45, "silver")'),
    ("absolute cut 44 -> 45 (both rules)", "absolute_cut: float = 44.0", "absolute_cut: float = 45.0", 3),
    ("increase cap 1.10 -> 1.20", "e > 1.10 * baseline", "e > 1.20 * baseline"),
    ("second-largest -> largest decline", "supported = declines[1]", "supported = declines[0]"),
    ("vectorised second-largest -> largest", "sup_method = order[:, 1]", "sup_method = order[:, 0]"),
    ("village share > -> >=", "passing.mean() > village_share + _EPS", "passing.mean() >= village_share - _EPS"),
    ("notification <= -> <", "notif_max + _EPS)", "notif_max - _EPS)"),
    ("examination >= -> >", "exam_min - _EPS) &", "exam_min + _EPS) &"),
    ("minimum estimates 2 -> 1", "if len(est) < 2:", "if len(est) < 1:"),
]


TESTS = ["tests/test_rules.py", "tests/test_sim_district.py", "tests/test_sim_panchayat.py"]


def main() -> int:
    base = subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTS],
                          cwd=ROOT, capture_output=True, text=True)
    if base.returncode != 0:
        print("unmutated test suite fails; mutation results would be meaningless")
        return 2
    survivors = 0
    print(f"{'mutant':45s} result")
    for mutant in MUTANTS:
        name, old, new, count = (*mutant, 1) if len(mutant) == 3 else mutant
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for item in ("src", "tests", "data", "pytest.ini"):
                src = ROOT / item
                (shutil.copytree if src.is_dir() else shutil.copy2)(src, tmp / item)
            target = tmp / RULES
            text = target.read_text(encoding="utf-8")
            if text.count(old) != count:
                print(f"{name:45s} ERROR: pattern found {text.count(old)} times, expected {count}")
                return 2
            target.write_text(text.replace(old, new), encoding="utf-8")
            r = subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                                *TESTS],
                               cwd=tmp, capture_output=True, text=True)
            killed = r.returncode != 0
            survivors += not killed
            print(f"{name:45s} {'killed' if killed else 'SURVIVED'}")
    print(f"survivors: {survivors}")
    return 1 if survivors else 0


if __name__ == "__main__":
    sys.exit(main())

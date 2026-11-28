"""Empirical analysis of the 2020 verification round (73 claimant districts)."""
from __future__ import annotations

import csv
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from .rules import AWARDS, district_award

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "jeyashree2022_table2.csv"
REPORTED = ROOT / "data" / "jeyashree2022_reported.json"
METHODS = ("indirect", "direct", "drug")
PAIRS = tuple(itertools.combinations(METHODS, 2))
BASELINE_SHIFTS = (0.8, 0.9, 1.1, 1.2)


def load(path: Path = CSV) -> dict:
    with Path(path).open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    est = np.array([[float(r[f"inc_{m}"]) if r[f"inc_{m}"] else np.nan for m in METHODS] for r in rows])
    return {"district": [r["district"] for r in rows], "state": [r["state"] for r in rows],
            "baseline": np.array([float(r["baseline"]) for r in rows]), "est": est}


def _awards(t: dict, cols=(0, 1, 2), shift: float = 1.0, **kw) -> list[str]:
    return [district_award(b * shift, [e[c] for c in cols], **kw) for b, e in zip(t["baseline"], t["est"])]


def _single_tiers(t: dict, j: int) -> np.ndarray:
    return np.array([AWARDS.index(district_award(b, [e[j], e[j]])) for b, e in zip(t["baseline"], t["est"])])


def weighted_kappa(a, b, k: int = len(AWARDS)) -> float:
    a, b = np.asarray(a), np.asarray(b)
    obs = np.zeros((k, k))
    for i, j in zip(a, b):
        obs[i, j] += 1
    obs /= obs.sum()
    exp = np.outer(obs.sum(1), obs.sum(0))
    w = np.array([[(i - j) ** 2 for j in range(k)] for i in range(k)]) / (k - 1) ** 2
    den = (w * exp).sum()
    return float(1 - (w * obs).sum() / den) if den > 0 else 1.0


def _robust_var(x: np.ndarray) -> float:
    x = x[~np.isnan(x)]
    return float((1.4826 * np.median(np.abs(x - np.median(x)))) ** 2)


def reproduce(t: dict) -> dict:
    rep = json.loads(REPORTED.read_text(encoding="utf-8"))
    out = {"counts": {}, "awards": {}}
    for key, flag in (("eighty_tb_free", True), ("eighty_gold", False)):
        aw = _awards(t, eighty_is_tb_free=flag)
        out["awards"][key] = dict(zip(t["district"], aw))
        out["counts"][key] = {a: aw.count(a) for a in AWARDS}
        out["counts"][key + "_any_award"] = sum(a != "none" for a in aw)
    out["reported"] = {a: rep[a] for a in AWARDS[1:]} | {"districts_awarded": rep["districts_awarded"]}
    return out


def agreement(t: dict) -> dict:
    logr = np.log(t["est"] / t["baseline"][:, None])
    dec = 1 - t["est"] / t["baseline"][:, None]
    tiers = np.column_stack([_single_tiers(t, j) for j in range(3)])
    complete = ~np.isnan(t["est"]).any(axis=1)
    res = {"spearman_decline": {}, "bland_altman": {}, "kappa": {}, "n_complete": int(complete.sum())}
    for a, b in PAIRS:
        i, j = METHODS.index(a), METHODS.index(b)
        ok = ~np.isnan(dec[:, i]) & ~np.isnan(dec[:, j])
        key = f"{a}_vs_{b}"
        rho = spearmanr(dec[ok, i], dec[ok, j]).statistic
        res["spearman_decline"][key] = float(rho) if not np.isnan(rho) else 1.0
        d = logr[ok, i] - logr[ok, j]
        m, s = float(d.mean()), float(d.std(ddof=1)) if ok.sum() > 1 else 0.0
        res["bland_altman"][key] = {"mean": m, "sd": s, "lower": m - 1.96 * s, "upper": m + 1.96 * s,
                                    "ratio_lower": float(np.exp(m - 1.96 * s)),
                                    "ratio_upper": float(np.exp(m + 1.96 * s)), "n": int(ok.sum())}
        res["kappa"][key] = weighted_kappa(tiers[ok, i], tiers[ok, j])
    differ = np.array([len(set(row)) > 1 for row in tiers[complete]])
    res["share_tiers_differ"] = float(differ.mean())
    res["single_method_tier_counts"] = {m: {a: int((tiers[complete, j] == k).sum()) for k, a in enumerate(AWARDS)}
                                        for j, m in enumerate(METHODS)}
    return res


def method_sigmas(t: dict) -> dict:
    lg = np.log(t["est"])
    v = {(a, b): _robust_var(lg[:, METHODS.index(a)] - lg[:, METHODS.index(b)]) for a, b in PAIRS}
    v.update({(b, a): x for (a, b), x in list(v.items())})
    out, flagged = {}, []
    for m in METHODS:
        o1, o2 = [x for x in METHODS if x != m]
        s2 = (v[(m, o1)] + v[(m, o2)] - v[(o1, o2)]) / 2
        if s2 < 0:
            flagged.append(m)
            s2 = 0.0
        out[m] = float(np.sqrt(s2))
    out["flagged_negative"] = flagged
    out["pair_robust_var"] = {f"{a}_vs_{b}": v[(a, b)] for a, b in PAIRS}
    return out


def fragility(t: dict) -> dict:
    full = _awards(t)
    res = {"awards_full": full, "changed_when_dropped": {}, "changed_baseline_shift": {}}
    any_change = np.zeros(len(full), bool)
    for j, m in enumerate(METHODS):
        cols = tuple(c for c in range(3) if c != j)
        alt = _awards(t, cols=cols)
        ch = np.array([x != y for x, y in zip(full, alt)])
        any_change |= ch
        res["changed_when_dropped"][m] = float(ch.mean())
    res["changed_any_drop"] = float(any_change.mean())
    res["n_changed_any_drop"] = int(any_change.sum())
    for s in BASELINE_SHIFTS:
        alt = _awards(t, shift=s)
        res["changed_baseline_shift"][str(s)] = float(np.mean([x != y for x, y in zip(full, alt)]))
    awarded = np.array([a != "none" for a in full])
    res["awarded_changed_any_drop"] = float(any_change[awarded].mean()) if awarded.any() else 0.0
    return res

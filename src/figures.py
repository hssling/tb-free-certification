"""Figures 1-3 from outputs/results.json and the 2020 table.

Usage: python -I src/figures.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbfree.empirical import METHODS, load  # noqa: E402
from tbfree.rules import AWARDS, district_parts  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
RES = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))

INK, MUTED, GRID = "#1f1f1d", "#6b6a63", "#d9d8d2"
METHOD_STYLE = {"indirect": ("#2a78d6", "o", "Notifications adjusted for under-reporting"),
                "direct": ("#eb6834", "s", "Community survey"),
                "drug": ("#1baf7a", "^", "Drug sales and use")}
TIER_COLOURS = {"none": "#d9d8d2", "bronze": "#86b6ef", "silver": "#5598e7", "gold": "#256abf", "tb_free": "#104281"}
TIER_LABELS = {"none": "No award", "bronze": "Bronze", "silver": "Silver", "gold": "Gold", "tb_free": "TB-free"}
EXAM_COLOURS = ("#86b6ef", "#5598e7", "#256abf", "#104281")

plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False})


def save(fig, name: str) -> None:
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{name}.tif", dpi=600, bbox_inches="tight", facecolor="white",
                pil_kwargs={"compression": "tiff_lzw"})
    plt.close(fig)


def cutlines(ax, vertical: bool = True) -> None:
    for c in (20, 40, 60, 80):
        (ax.axvline if vertical else ax.axhline)(c, color=GRID, lw=0.8, ls="--", zorder=0)


def figure1() -> None:
    t = load()
    dec = 100 * (1 - t["est"] / t["baseline"][:, None])
    _, _, supported, _ = district_parts(t["baseline"], t["est"])
    order = np.argsort(np.nan_to_num(supported, neginf=-9))
    n = len(order)
    fig, ax = plt.subplots(figsize=(6.3, 9.6))
    lo = -100
    for j, m in enumerate(METHODS):
        col, mk, lab = METHOD_STYLE[m]
        x = dec[order, j]
        clipped = x < lo
        ax.scatter(np.where(clipped, lo, x), np.arange(n), s=14, marker=mk, color=col, edgecolor="white",
                   linewidth=0.4, label=lab, zorder=3)
        ax.scatter(np.full(clipped.sum(), lo - 4), np.arange(n)[clipped], s=10, marker="<", color=col, zorder=3)
    cutlines(ax)
    ax.axvline(0, color=MUTED, lw=0.6)
    ax.set_yticks(np.arange(n), [t["district"][i] for i in order], fontsize=5.5)
    ax.set_ylim(-1, n + 1.2)
    ax.set_xlim(lo - 8, 100)
    ax.set_xlabel("Decline in TB incidence, 2015 to 2020 (%)")
    for c, lab in zip((20, 40, 60, 80), ("Bronze", "Silver", "Gold", "TB-free")):
        ax.text(c + 1, n - 0.3, lab, fontsize=6.5, color=MUTED, va="bottom")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, fontsize=6.5, handletextpad=0.2,
              columnspacing=1.0)
    ax.grid(axis="y", color=GRID, lw=0.3)
    save(fig, "Figure_1")


def figure2() -> None:
    g = RES["district_sim"]["grid_m30"][RES["district_sim"]["main_key"]]
    d = np.array(sorted(float(k) for k in g))
    probs = np.array([[g[str(k) if str(k) in g else f"{k:.1f}"][a] for a in AWARDS] for k in d])
    fig, ax = plt.subplots(figsize=(6.3, 3.4))
    bottom = np.zeros(len(d))
    for i, a in enumerate(AWARDS):
        ax.fill_between(100 * d, 100 * bottom, 100 * (bottom + probs[:, i]), color=TIER_COLOURS[a],
                        edgecolor="white", linewidth=1.0, label=TIER_LABELS[a])
        bottom += probs[:, i]
    for c in (20, 40, 60, 80):
        ax.axvline(c, color="white", lw=1.2, ls="--")
    ax.set_xlim(0, 90)
    ax.set_ylim(0, 100)
    ax.set_xlabel("True decline in TB incidence since 2015 (%)")
    ax.set_ylabel("Simulated districts (%)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=7, reverse=True)
    save(fig, "Figure_2")


def figure3() -> None:
    g = RES["panchayat_sim"]["lgd_mar2025"]["grid"]
    inc = (25.0, 44.0, 100.0, 187.0, 300.0)
    exams = (20.0, 30.0, 50.0, 70.0)
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9), sharey=True)
    titles = {"handbook": "A. Handbook: examined ≥ 50 and\nnotified ≤ 2 per 1000",
              "alternative": "B. Alternative: examined ≥ 30 and\nnotified ≤ 1 per 1000"}
    for ax, v in zip(axes, ("handbook", "alternative")):
        for e, col in zip(exams, EXAM_COLOURS):
            y = [100 * g[f"{v}_inc{i}_exam{e}_det0.7"] for i in inc]
            ax.plot(inc, y, color=col, lw=2, marker="o", ms=4, label=f"{e:.0f} per 1000")
        ax.axvline(187, color=MUTED, lw=0.6, ls=":")
        ax.text(190, 2, "India 2024", fontsize=6.5, color=MUTED, va="bottom")
        ax.set_title(titles[v], fontsize=7, color=INK, loc="left")
        ax.set_xlabel("True TB incidence (per 100 000 per year)")
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color=GRID, lw=0.3)
    axes[0].set_ylabel("Panchayats certified (%)")
    axes[0].legend(title="People examined per year", title_fontsize=7, fontsize=7, loc="upper right",
                   bbox_to_anchor=(1.0, 0.98))
    save(fig, "Figure_3")


if __name__ == "__main__":
    figure1()
    figure2()
    figure3()
    print("wrote", sorted(p.name for p in OUT.glob("Figure_*.png")))

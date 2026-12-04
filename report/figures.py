"""Draw the three figures of the report into report/out/.

Usage:  python report/figures.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent / "out"
NAVY, ORANGE, GREY, MID = "#14213D", "#B34A18", "#888888", "#5B6C8F"


def box(ax, x, y, w, h, text, color=NAVY, fill="#EEF1F7"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fill, ec=color, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9, color="#111")


def arrow(ax, a, b, text=""):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=12, color=GREY, lw=1.2))
    if text:
        ax.text((a[0] + b[0]) / 2, a[1] + 0.05, text, ha="center", fontsize=8, color="#333")


def architecture():
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.set_xlim(0, 1.2)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, 0.00, 0.57, 0.24, 0.36, "Faker generator\n(tr_TR + en_US, seed)\ngenerator.py\nedge_cases.py\nscenarios.py",
        ORANGE, "#FBEDE6")
    box(ax, 0.00, 0.12, 0.24, 0.26, "Requirements\nREQUIREMENTS.md\n-> spec.py (oracle)", ORANGE, "#FBEDE6")
    box(ax, 0.44, 0.62, 0.24, 0.26, "Replay loader\nloader.py\n+ quality.py checks")
    box(ax, 0.90, 0.62, 0.28, 0.26, "LibraryService\nvalidators, rules\nmodels, service")
    box(ax, 0.90, 0.12, 0.28, 0.26, "Flask REST API\napi.py")
    box(ax, 0.44, 0.12, 0.24, 0.26, "pytest suite\nunit, api, e2e, data")
    arrow(ax, (0.255, 0.75), (0.43, 0.75), "data, scenarios")
    arrow(ax, (0.695, 0.75), (0.89, 0.75), "add / borrow / return")
    arrow(ax, (0.255, 0.25), (0.43, 0.25), "expected values")
    arrow(ax, (0.695, 0.25), (0.89, 0.25), "HTTP requests")
    arrow(ax, (1.04, 0.39), (1.04, 0.61))
    arrow(ax, (0.56, 0.39), (0.56, 0.61))
    fig.savefig(OUT / "fig1_architecture.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def states():
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, 0.02, 0.40, 0.12, 0.2, "start")
    box(ax, 0.25, 0.40, 0.17, 0.2, "ACTIVE")
    box(ax, 0.55, 0.05, 0.17, 0.2, "OVERDUE")
    box(ax, 0.80, 0.40, 0.17, 0.2, "RETURNED")
    ax.add_patch(FancyArrowPatch((0.14, 0.5), (0.25, 0.5), arrowstyle="-|>", mutation_scale=12, color=GREY))
    ax.text(0.195, 0.53, "borrow", ha="center", fontsize=8)
    ax.add_patch(FancyArrowPatch((0.42, 0.5), (0.80, 0.5), arrowstyle="-|>", mutation_scale=12, color=GREY))
    ax.text(0.61, 0.53, "return (fee 0)", ha="center", fontsize=8)
    ax.add_patch(FancyArrowPatch((0.38, 0.40), (0.56, 0.20), arrowstyle="-|>", mutation_scale=12, color=GREY))
    ax.text(0.36, 0.22, "day after\ndue date", fontsize=8)
    ax.add_patch(FancyArrowPatch((0.70, 0.20), (0.84, 0.40), arrowstyle="-|>", mutation_scale=12, color=GREY))
    ax.text(0.79, 0.17, "return\n(fee 2 TL/day, max 50)", fontsize=8)
    ax.annotate("", xy=(0.36, 0.60), xytext=(0.30, 0.60),
                arrowprops=dict(arrowstyle="-|>", connectionstyle="arc3,rad=-1.6", color=GREY))
    ax.text(0.26, 0.82, "renew (once)", fontsize=8)
    ax.text(0.80, 0.80, "final: no return,\nno renew", fontsize=8, color=ORANGE)
    ax.text(0.55, 0.30, "no renew", fontsize=8, color=ORANGE)
    fig.savefig(OUT / "fig2_states.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def comparison():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 3.0), gridspec_kw={"width_ratios": [3, 4]})
    names = ["Hand-written", "Faker", "Faker +\nedge cases"]
    hits = [1, 3, 12]
    a1.bar(names, hits, color=[GREY, MID, NAVY])
    a1.set_title("Boundary targets hit (of 12)", fontsize=10)
    a1.set_ylim(0, 13.5)
    for i, v in enumerate(hits):
        a1.text(i, v + 0.3, str(v), ha="center", fontsize=9)
    groups = ["Hand-written\ntests", "Data tests\nv1 (shared\noracle)", "Data tests\nv2\n(spec.py)",
              "Data tests\nv3\n(scenarios)"]
    killed = [14, 7, 11, 14]
    a2.bar(groups, killed, color=[GREY, ORANGE, MID, NAVY])
    a2.set_title("Mutants M1-M14 killed (of 14)", fontsize=10)
    a2.set_ylim(0, 15.5)
    for i, v in enumerate(killed):
        a2.text(i, v + 0.3, str(v), ha="center", fontsize=9)
    for a in (a1, a2):
        a.tick_params(labelsize=8)
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "fig3_comparison.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    architecture()
    states()
    comparison()
    print(f"Figures written to {OUT}")

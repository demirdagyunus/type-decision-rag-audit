"""Figure 6: the evidence-loss experiment with G-large (first 200 answerable test questions).
For each condition, EM as run and EM after the gold passages it dropped are added back;
the dashed line is EM with the full ten-passage pool.

Reads results/blockC/evidence_<dataset>.json. Run from the jev-benchmark repo root:
    python paper/figures/fig06_evidence.py [--results DIR] [--out DIR]
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
RESULTS = Path("results/blockC")
JEV = "#1F4E9E"
LOSS = "#C0392B"
GREY = "#7A8594"
DATASETS = [("hotpotqa", "HotpotQA"), ("2wiki", "2WikiMultihopQA")]
CONDITIONS = [
    ("k5-fnone", "top-5, no filter"),
    ("k5-f0.5-standard", "top-5, filter 0.5"),
    ("k8-f0.3-standard", "top-8, filter 0.3"),
    ("k8-f0.3-bridge", "top-8, filter 0.3, bridge-aware"),
]


def draw(results: Path, out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.4), sharey=True)
    for ax, (key, title) in zip(axes, DATASETS):
        data = json.loads((results / f"evidence_{key}.json").read_text())
        rows = {s["condition"]: s for s in data["summaries"] if s["generator"] == "large"}
        n = rows["k10-fnone"]["n"]
        full = rows["k10-fnone"]["em"]
        ax.axvline(full, color=GREY, ls="--", lw=0.9, zorder=1)
        ax.text(full - 0.008, len(CONDITIONS) - 0.35, f"full pool {full:.3f}", fontsize=6.5, color=GREY,
                ha="right", va="bottom")
        for i, (cond, _) in enumerate(CONDITIONS):
            y = len(CONDITIONS) - 1 - i
            base, gold = rows[cond]["em"], rows[f"{cond}+gold"]["em"]
            ax.annotate("", xy=(gold, y), xytext=(base, y),
                        arrowprops=dict(arrowstyle="->", color=JEV, lw=1.0, shrinkA=3, shrinkB=3))
            ax.scatter(base, y, s=24, color=LOSS, zorder=3)
            ax.scatter(gold, y, s=24, color=JEV, marker="D", zorder=3)
            ax.text(1.02, y, f"{rows[cond]['all_gold_rate']:.0%}", transform=ax.get_yaxis_transform(),
                    fontsize=7, va="center", ha="left", color=LOSS)
        ax.text(1.02, len(CONDITIONS) - 0.35, "all gold\nkept", transform=ax.get_yaxis_transform(),
                fontsize=6.5, va="bottom", ha="left", color=LOSS)
        ax.set_title(f"{title} (n={n})", loc="left")
        ax.set_xlim(0.1, 0.7)
        ax.set_ylim(-0.6, len(CONDITIONS) - 0.1)
        ax.set_xlabel("EM, G-large")
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(CONDITIONS)))
    axes[0].set_yticklabels([label for _, label in CONDITIONS][::-1])
    handles = [plt.Line2D([], [], marker="o", ls="", color=LOSS, label="as run"),
               plt.Line2D([], [], marker="D", ls="", color=JEV, label="dropped gold passages added back"),
               plt.Line2D([], [], ls="--", color=GREY, label="full ten-passage pool")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.55, 1.0), ncol=3, frameon=False)
    fig.tight_layout(w_pad=3.5)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig06_evidence.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    args = parser.parse_args()
    print(draw(args.results, args.out))

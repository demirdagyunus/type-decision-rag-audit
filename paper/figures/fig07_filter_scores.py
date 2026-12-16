"""Figure 7: Jev and Clef-Flash filter probabilities P(needed) for gold and other passages,
answerable questions, per question set. The dashed line is the filter threshold that P4 and
P4-open shared in the first stage.

Reads the P4 and P4o logs under runs/. Run from the jev-benchmark repo root with the
project environment:
    python paper/figures/fig07_filter_scores.py [--out DIR]
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.logging.jsonl import JsonlLogger
from jevbench.settings import get_settings

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
SETS = [("c_", "H-125", 0.3), ("cx_hotpotqa_", "HotpotQA-375", 0.5), ("cx_2wiki_", "2Wiki-375", 0.5)]
MODELS = [("P4", "Jev", "#1F4E9E"), ("P4o", "Clef-Flash", "#C46A1B")]


def scores(prefix: str, pipeline: str) -> tuple[list[float], list[float]]:
    settings = get_settings()
    paths = sorted(settings.runs_dir.glob(f"{prefix}{pipeline}-large-*/calls.jsonl"))
    rows = JsonlLogger(paths[-1].parent.name, settings).read()
    gold, other = [], []
    for row in rows:
        if row.role != "filter" or "#no-gold" in row.example_id or not row.valid_output:
            continue
        prob = row.meta.get("positive_prob")
        if prob is None:
            continue
        (gold if row.gold_label else other).append(float(prob))
    return gold, other


def draw(out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=True)
    for ax, (prefix, title, threshold) in zip(axes, SETS):
        data, positions, colours, hatches = [], [], [], []
        for m, (pipeline, _, colour) in enumerate(MODELS):
            gold, other = scores(prefix, pipeline)
            share = sum(p >= threshold for p in gold) / len(gold)
            for k, values in enumerate((gold, other)):
                data.append(values)
                positions.append(m * 2.6 + k)
                colours.append(colour)
                hatches.append(k == 1)
            ax.text(m * 2.6, 1.04, f"{share:.0%}", ha="center", fontsize=6.5, color=colour)
        parts = ax.boxplot(data, positions=positions, widths=0.7, patch_artist=True, showfliers=False,
                           medianprops=dict(color="black", lw=1.0), whiskerprops=dict(lw=0.8),
                           capprops=dict(lw=0.8))
        for box, colour, light in zip(parts["boxes"], colours, hatches):
            box.set_facecolor("white" if light else colour)
            box.set_edgecolor(colour)
            box.set_alpha(1.0 if not light else 0.9)
        ax.axhline(threshold, color="#555555", ls="--", lw=0.8)
        ax.set_xticks([0, 1, 2.6, 3.6])
        ax.set_xticklabels(["gold", "other", "gold", "other"])
        ax.set_title(title, loc="left", pad=12)
        ax.set_ylim(-0.03, 1.1)
        for m, (_, name, colour) in enumerate(MODELS):
            ax.text(m * 2.6 + 0.5, -0.27, name, ha="center", fontsize=7.5, color=colour,
                    transform=ax.get_xaxis_transform())
    axes[0].set_ylabel("P(needed)")
    fig.tight_layout(w_pad=1.2)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig07_filter_scores.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    print(draw(parser.parse_args().out))

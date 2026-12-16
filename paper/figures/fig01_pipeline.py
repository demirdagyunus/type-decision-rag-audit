"""Figure 1: a RAG pipeline, its decision slots, and the three levels at which the paper measures them.

Schematic; reads no data. Run from the jev-benchmark repo root:
    python paper/figures/fig01_pipeline.py            # writes to the paper folder
    python paper/figures/fig01_pipeline.py --out DIR
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"

JEV = "#1F4E9E"
SLOT_FILL = "#E8EFFA"
PLAIN_FILL = "#F3F5F8"
GREY = "#5F6B7A"
GOLD = "#B8860B"
ALARM = "#C0392B"

# (label, is decision slot, component metric shown above it)
STAGES = [
    ("Question", False, None),
    ("Retrieval\n(top-10)", False, None),
    ("Rerank\n(A1)", True, "NDCG@10"),
    ("Filter\n(A2)", True, "AUROC"),
    ("Abstain\n(A4)", True, "accuracy,\nAURC"),
    ("Model\nrouting", True, None),
    ("Generator", False, None),
    ("Support\ncheck (A5)", True, "claim F1"),
    ("Answer", False, None),
]


def draw(out: Path) -> Path:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "savefig.dpi": 400,
                         "savefig.bbox": "tight", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.2, 2.65))
    ax = fig.add_axes((0, 0, 1, 1))  # one data unit = one inch
    ax.set_xlim(0, 7.2)
    ax.set_ylim(0.05, 2.7)
    ax.axis("off")

    width, height, gap, y = 0.72, 0.46, 0.08, 1.15
    centers = []
    for i, (label, slot, metric) in enumerate(STAGES):
        x = 0.02 + i * (width + gap)
        ax.add_patch(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0,rounding_size=0.06",
                                    facecolor=SLOT_FILL if slot else PLAIN_FILL,
                                    edgecolor=JEV if slot else GREY, linewidth=1.1 if slot else 0.7))
        ax.text(x + width / 2, y + height / 2, label, ha="center", va="center", fontsize=7,
                color=JEV if slot else "black")
        centers.append(x + width / 2)
        if i:
            ax.add_patch(FancyArrowPatch((x - gap + 0.01, y + height / 2), (x - 0.01, y + height / 2),
                                         arrowstyle="-|>", mutation_scale=7, color=GREY, linewidth=0.8))
        if metric:
            ax.text(x + width / 2, y + height + 0.1, metric, ha="center", va="bottom", fontsize=7, color=GREY)

    # Component level: bracket over the decision slots.
    top = 2.15
    ax.plot([centers[2] - width / 2, centers[7] + width / 2], [top, top], color=JEV, linewidth=0.8)
    for c in (centers[2] - width / 2, centers[7] + width / 2):
        ax.plot([c, c], [top, top - 0.08], color=JEV, linewidth=0.8)
    ax.text(centers[2] - width / 2, top + 0.07,
            "Component level: each decision scored alone (Blocks A, B)", fontsize=8, color=JEV, va="bottom")

    # Pipeline level: bracket under the whole pipeline.
    bottom = 0.36
    ax.plot([centers[0] - width / 2, centers[-1] + width / 2], [bottom, bottom], color="black", linewidth=0.8)
    for c in (centers[0] - width / 2, centers[-1] + width / 2):
        ax.plot([c, c], [bottom, bottom + 0.08], color="black", linewidth=0.8)
    ax.text(centers[-1] + width / 2, bottom - 0.07,
            "Pipeline level: exact match and API cost per 1k questions (Block C)",
            fontsize=8, ha="right", va="top")

    # Mechanism: gold passages dropped by the filter are put back before generation.
    ax.add_patch(FancyArrowPatch((centers[3], y - 0.02), (centers[6], y - 0.02),
                                 connectionstyle="arc3,rad=0.3", arrowstyle="-|>", mutation_scale=8,
                                 color=GOLD, linewidth=1.0, linestyle=(0, (3, 2))))
    ax.text((centers[3] + centers[6]) / 2, 0.52, "Mechanism: dropped gold passages re-inserted before generation",
            fontsize=8, color=GOLD, ha="center", va="center")

    # Key for the slots.
    ax.add_patch(FancyBboxPatch((centers[0] - width / 2, 2.48), 0.16, 0.11,
                                boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=SLOT_FILL, edgecolor=JEV, linewidth=1.0))
    ax.text(centers[0] - width / 2 + 0.22, 2.535,
            "decision slot: filled by Jev, an LLM, a cross-encoder or an open decision model, depending on the pipeline",
            fontsize=7, va="center")

    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig01_pipeline.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    print(draw(parser.parse_args().out))


if __name__ == "__main__":
    main()

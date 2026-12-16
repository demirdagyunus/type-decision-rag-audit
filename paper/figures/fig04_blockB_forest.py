"""Figure 4: Block B, each model minus Jev on the role's primary metric, with 95% bootstrap
intervals. Filled markers: significant after Holm correction across all 58 comparisons.

Reads results/blockB/comparisons.json. Run from the jev-benchmark repo root:
    python paper/figures/fig04_blockB_forest.py [--comparisons PATH] [--out DIR]
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
COMPARISONS = Path("results/blockB/comparisons.json")

LLM = "#4D5A6A"
OPEN = "#C46A1B"
JEV = "#1F4E9E"
ROLES = [("a1_rerank", "A1 Rerank (NDCG@10)"), ("a2_filter", "A2 Filter (F1)"),
         ("a3a", "A3a Retrieval need (F1)"), ("a3b", "A3b Query type (macro-F1)"),
         ("a4_abstention", "A4 Abstention (AUROC)"), ("a5_groundedness", "A5 Groundedness (claim F1)")]
NAMES = {
    "qwen/qwen3-14b": "Qwen3-14B", "qwen/qwen3-30b-a3b-instruct-2507": "Qwen3-30B-A3B",
    "openai/gpt-oss-120b": "gpt-oss-120b", "meta-llama/llama-3.3-70b-instruct": "Llama-3.3-70B",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5", "openai/gpt-5.4-nano": "GPT-5.4-nano",
    "anthropic/claude-sonnet-5.5": "Claude Sonnet 5.5", "anthropic/claude-opus-5.5": "Claude Opus 5.5",
    "cloudflare/clef-flash": "Clef-Flash", "cloudflare/clef": "Clef",
}
ORDER = list(NAMES)
MARGIN = 0.05


def draw(comparisons: Path, out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    data = json.loads(comparisons.read_text())
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharey=True)
    ylabels = [NAMES[m] for m in ORDER][::-1]
    for ax, (role, title) in zip(axes.flat, ROLES):
        by_model = {c["model"]: c for c in data[role]["vs_jev"]}
        jev = data[role]["quality"]["typesafe/jev-1.14"]["quality"]
        ax.axvspan(-MARGIN, MARGIN, color="#EEF1F5", zorder=0, lw=0)
        ax.axvline(0, color=JEV, lw=1.0, zorder=1)
        for i, model in enumerate(ORDER[::-1]):
            c = by_model.get(model)
            if c is None:
                ax.text(-0.30, i, "not run", fontsize=6, color="#8A94A3", ha="left", va="center")
                continue
            colour = OPEN if model.startswith("cloudflare/") else LLM
            marker = "s" if model.startswith("cloudflare/") else "o"
            sig = c["p_holm"] < 0.05
            ax.plot([c["low95"], c["high95"]], [i, i], color=colour, lw=1.0, zorder=2)
            ax.scatter(c["diff"], i, s=20, marker=marker, zorder=3, edgecolor=colour, lw=1.0,
                       facecolor=colour if sig else "white")
        ax.set_title(f"{title}\nJev = {jev:.3f}", loc="left")
        ax.set_yticks(range(len(ORDER)))
        ax.set_yticklabels(ylabels)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(-0.40, 0.52)
        ax.set_ylim(-0.7, len(ORDER) - 0.3)
    for ax in axes[1]:
        ax.set_xlabel("model − Jev")
    fig.text(0.13, -0.035, "← Jev better", fontsize=7, color=JEV, ha="left")
    fig.text(0.98, -0.035, "model better →", fontsize=7, color="#333333", ha="right")
    handles = [
        plt.Line2D([], [], marker="o", ls="", markerfacecolor=LLM, markeredgecolor=LLM, label="LLM, significant (Holm)"),
        plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=LLM, label="LLM, not significant"),
        plt.Line2D([], [], marker="s", ls="", markerfacecolor=OPEN, markeredgecolor=OPEN, label="open decision model"),
        plt.Rectangle((0, 0), 1, 1, color="#EEF1F5", label="equivalence margin ±0.05"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.55, 1.0), ncol=4, frameon=False,
               handletextpad=0.3, columnspacing=1.0)
    fig.tight_layout(w_pad=0.6, h_pad=1.2)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig04_blockB_forest.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparisons", type=Path, default=COMPARISONS)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    args = parser.parse_args()
    print(draw(args.comparisons, args.out))

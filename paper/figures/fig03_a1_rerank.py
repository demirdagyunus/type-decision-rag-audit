"""Figure 3: A1 reranking in Block A. NDCG@10 of the first-stage list and of the list
reranked by Jev's relevance probability, for four BEIR datasets and two retrievers.

Reads results/blockA/blockA_metrics.json (written by paper/analysis/blockA_analyze.py). Run from the jev-benchmark repo root:
    python paper/figures/fig03_a1_rerank.py [--metrics PATH] [--out DIR]
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
METRICS = Path("results/blockA/blockA_metrics.json")

JEV = "#1F4E9E"
GREY = "#7A8594"
NAMES = {"scifact": "SciFact", "nfcorpus": "NFCorpus", "fiqa": "FiQA", "trec-covid": "TREC-COVID"}
RETRIEVERS = {"bm25": "BM25", "dense": "dense"}
ORDER = ["scifact", "nfcorpus", "fiqa", "trec-covid"]


def rows(metrics: Path) -> list[dict]:
    data = json.loads(metrics.read_text())
    test = [r for r in data["A1"] if r["split"] == "test"]
    test.sort(key=lambda r: (ORDER.index(r["dataset"]), r["retriever"]))
    return test


def draw(metrics: Path, out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42})
    data = rows(metrics)
    fig, ax = plt.subplots(figsize=(3.5, 2.9))
    for i, r in enumerate(data):
        y = len(data) - 1 - i
        base, jev = r["retrieval_ndcg@10"], r["jev_ndcg@10"]
        ax.plot([base, jev], [y, y], color="#C9CFD8", lw=2.2, zorder=1, solid_capstyle="round")
        lo, hi = r["retrieval_ndcg@10_ci"]
        ax.plot([lo, hi], [y + 0.17, y + 0.17], color=GREY, lw=0.8, zorder=2)
        lo, hi = r["jev_ndcg@10_ci"]
        ax.plot([lo, hi], [y - 0.17, y - 0.17], color=JEV, lw=0.8, zorder=2)
        ax.scatter(base, y, s=22, facecolor="white", edgecolor=GREY, lw=1.1, zorder=3, marker="o")
        ax.scatter(jev, y, s=24, color=JEV, zorder=4, marker="D")
        ax.text(1.005, y, f"+{jev - base:.2f}", va="center", ha="left", fontsize=7, color=JEV,
                transform=ax.get_yaxis_transform())
    labels = [f"{NAMES[r['dataset']]}, {RETRIEVERS[r['retriever']]} (n={r['eval_queries']})" for r in data]
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels(labels[::-1])
    ax.set_xlabel("NDCG@10 (test)")
    ax.set_xlim(0.35, 1.0)
    ax.set_ylim(-0.6, len(data) - 0.4)
    ax.tick_params(axis="y", length=0)
    ax.scatter([], [], s=22, facecolor="white", edgecolor=GREY, lw=1.1, label="first-stage list")
    ax.scatter([], [], s=24, color=JEV, marker="D", label="reranked by Jev")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, handletextpad=0.3, columnspacing=1.2)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig03_a1_rerank.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=METRICS)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    print(draw(parser.parse_args().metrics, parser.parse_args().out))

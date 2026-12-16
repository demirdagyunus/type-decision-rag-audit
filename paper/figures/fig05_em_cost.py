"""Figure 5: Block C, change in EM against P0 versus API cost relative to P0, for the main pipelines,
per question set (columns) and generator (rows). Final runs: P4 and P5 from the a13f14
reruns, every other pipeline from its untagged run (no threshold involved for P0–P3).

Run from the jev-benchmark repo root with the project environment:
    python paper/figures/fig05_em_cost.py [--out DIR]
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.analysis.blockC import load_traces
from jevbench.engine.budget import block_c_config
from jevbench.metrics.bootstrap import paired_difference_ci
from jevbench.roles.blockC.metrics import summarise

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
TAG = "a13f14"
SETS = [("c_", "H-125"), ("cx_hotpotqa_", "HotpotQA-375"), ("cx_2wiki_", "2Wiki-375")]
GENERATORS = [("large", "G-large (Claude Sonnet 5.5)"), ("small", "G-small (Qwen3-30B-A3B)")]
SHOWN = ["P0", "P1", "P2", "P3", "P3o", "P4", "P5"]
LABEL = {"P3o": "P3-open"}
JEV = "#1F4E9E"
BASE = "#C0392B"
OTHER = "#7A8594"


def points(prefix: str, generator: str) -> dict[str, tuple[float, float, float, float]]:
    """Per pipeline: (API cost / P0's API cost, ΔEM vs P0, CI low, CI high) on paired answerable questions."""
    cfg = block_c_config()
    traces = load_traces(prefix=prefix, tag=TAG)
    summaries = summarise(traces, retrieval_per_query=0.0, human_usd=0.0,
                          jev_price_per_m=float(cfg["jev"]["price_in_per_m"]))
    api = {s.pipeline: s.cost_per_1k for s in summaries if s.generator == generator}
    ems: dict[str, dict[str, float]] = {}
    for row in traces:
        if row.role == "trace" and row.meta.get("generator_size") == generator and row.meta.get("answerable"):
            ems.setdefault(row.variant, {})[row.example_id] = float(row.meta.get("em") or 0.0)
    base = ems["P0"]
    out = {}
    for name in SHOWN[1:]:
        if name in api and name in ems:
            shared = sorted(set(ems[name]) & set(base))
            ci = paired_difference_ci([ems[name][q] for q in shared], [base[q] for q in shared])
            out[name] = (api[name] / api["P0"], ci.mean, ci.low, ci.high)
    return out


STYLE = {"P1": ("^", OTHER, "P1 Haiku rerank"), "P2": ("s", OTHER, "P2 cross-encoder rerank"),
         "P3": ("o", OTHER, "P3 Jev rerank"), "P3o": ("o", "white", "P3-open Clef-Flash rerank"),
         "P4": ("D", JEV, "P4 Jev rerank + filter"), "P5": ("P", JEV, "P5 = P4 + abstain")}
OFFSET = {"P1": -0.20, "P2": -0.12, "P3": -0.04, "P3o": 0.04, "P4": 0.12, "P5": 0.20}


def draw(out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharex=True, sharey=True)
    for r, (generator, gname) in enumerate(GENERATORS):
        for c, (prefix, sname) in enumerate(SETS):
            ax = axes[r, c]
            ax.axhline(0, color=BASE, lw=0.8, zorder=1)
            ax.axvline(1, color=BASE, lw=0.8, zorder=1)
            ax.scatter(1, 0, s=30, color=BASE, zorder=4)
            for name, (x, y, lo, hi) in points(prefix, generator).items():
                marker, colour, _ = STYLE[name]
                edge = OTHER if colour == "white" else colour
                xs = x * (1 + OFFSET[name] * 0.15)
                ax.plot([xs, xs], [lo, hi], color=edge, lw=0.8, zorder=2)
                ax.scatter(xs, y, s=26 if name in ("P4", "P5") else 18, marker=marker, facecolor=colour,
                           edgecolor=edge, lw=0.8, zorder=3)
            ax.set_xscale("log")
            ax.set_xticks([0.5, 1, 2, 5])
            ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}×"))
            ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            if r == 0:
                ax.set_title(sname, loc="left")
            if c == 0:
                ax.set_ylabel(f"{gname}\nΔEM vs P0")
            if r == 1:
                ax.set_xlabel("API cost relative to P0 (log)")
    axes[0, 0].set_xlim(0.4, 7)
    handles = [plt.Line2D([], [], marker="o", ls="", color=BASE, label="P0 no decisions")]
    for name, (marker, colour, label) in STYLE.items():
        edge = OTHER if colour == "white" else colour
        handles.append(plt.Line2D([], [], marker=marker, ls="", markerfacecolor=colour,
                                  markeredgecolor=edge, label=label))
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.53, 1.0), ncol=4, frameon=False,
               handletextpad=0.2, columnspacing=1.0)
    fig.tight_layout(w_pad=0.8, h_pad=1.0)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig05_em_cost.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    print(draw(parser.parse_args().out))

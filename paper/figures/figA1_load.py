"""Figure A1: Block D load test. Throughput and 95th-percentile latency of Jev against the
number of concurrent requests, read from the D2 table of results/blockD/report.md.

Run from the jev-benchmark repo root:
    python paper/figures/figA1_load.py [--report PATH] [--out DIR]
"""

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"
REPORT = Path("results/blockD/report.md")
JEV = "#1F4E9E"
GREY = "#5F6B7A"


def load_rows(report: Path) -> list[tuple[int, float, float, float]]:
    text = report.read_text()
    block = text.split("## D2 Load", 1)[1].split("##", 1)[0]
    rows = []
    for line in block.splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)%", line)
        if m:
            rows.append((int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))
    return rows


def draw(report: Path, out: Path) -> Path:
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 400,
                         "savefig.bbox": "tight", "pdf.fonttype": 42})
    rows = load_rows(report)
    conc = [r[0] for r in rows]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.3))
    a.plot(conc, [r[1] for r in rows], marker="o", color=JEV, lw=1.2, ms=4)
    a.set_ylabel("requests per second")
    b.plot(conc, [r[2] / 1000 for r in rows], marker="o", color=JEV, lw=1.2, ms=4)
    b.axhline(0.8, color=GREY, ls="--", lw=0.8)
    b.text(1.1, 0.85, "800 ms", fontsize=6.5, color=GREY, va="bottom")
    b.set_ylabel("95th-percentile latency (s)")
    for ax in (a, b):
        ax.set_xscale("log", base=2)
        ax.set_xticks(conc)
        ax.set_xticklabels([str(c) for c in conc])
        ax.set_xlabel("concurrent requests")
        ax.axvline(32, color=GREY, ls=":", lw=0.8)
    fig.tight_layout(w_pad=2.0)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "figA1_load.png"
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    args = parser.parse_args()
    print(draw(args.report, args.out))

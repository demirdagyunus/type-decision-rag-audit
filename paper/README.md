# Paper: figures, tables and the analyses behind them

This folder holds the code that produces every figure and computed table in the paper
*Decision Accuracy Is Not Answer Quality: An End-to-End Audit of a Typed Decision Model in
Retrieval-Augmented Generation*. Run everything from the repository root.

```
paper/
  analysis/   scripts that turn raw call logs (runs/) into the summaries in results/
  figures/    one script per figure; each writes a PNG (default: the paper's figures folder)
```

Every script takes `--out DIR` to choose where the PNG goes.

## Figures

| Figure | Script | Reads | Needs `runs/` |
|---|---|---|---|
| 1 Pipeline and decision slots | `figures/fig01_pipeline.py` | nothing (schematic) | no |
| 2 One typed decision (A2) | `figures/fig02_typed_decision.py` | nothing (text taken from the code) | no |
| 3 A1 reranking, Block A | `figures/fig03_a1_rerank.py` | `results/blockA/blockA_metrics.json` | no |
| 4 Block B, model minus Jev | `figures/fig04_blockB_forest.py` | `results/blockB/comparisons.json` | no |
| 5 Block C, ΔEM against relative cost | `figures/fig05_em_cost.py` | Block C logs (tag `a13f14`) | yes |
| 6 Evidence-loss experiment | `figures/fig06_evidence.py` | `results/blockC/evidence_{hotpotqa,2wiki}.json` | no |
| 7 Filter probabilities, Jev and Clef-Flash | `figures/fig07_filter_scores.py` | P4 and P4o logs | yes |
| A1 Load test, Block D | `figures/figA1_load.py` | `results/blockD/report.md` | no |

Figures 5 and 7 import `jevbench`, so run them with the project environment
(`uv run python paper/figures/fig05_em_cost.py`).

## Tables and numbers

| In the paper | Source |
|---|---|
| Table 1, Section 4.1 (data sizes) | `configs/roles/*.yaml`, `configs/blockB.yaml` |
| Table 2 (models, providers, prices) | `configs/blockB.yaml`, `configs/model_capabilities.json` |
| Table 3 (pipeline matrix) | `src/jevbench/roles/blockC/pipelines.py` |
| Table 4 (thresholds) | `results/blockC/calibration_*.json`, `results/faz1/abstain_v2_dev.md`, `results/faz1/filter_v2_dev.md` |
| Section 5.1, Table 5 | `results/blockA/blockA_metrics.json`, `results/blockA/a6_metrics.json` |
| Section 5.2, Table 6 | `results/blockB/comparisons.json`, `results/blockB/report.md`, `results/faz1/a5_baselines.md` |
| Section 6, Table 7 | `results/blockC/report*_a13f14.md` |
| Section 7 | `results/blockC/evidence_*.md`, `results/faz1/filter_v2_{dev,test}.md`, `results/blockC/report*.md` |
| Section 8 | `results/faz2/`, `results/faz1/abstain_v2.md`, `results/leakage/report.md`, `results/blockD/report.md` |
| Appendix A | `results/faz2/tang_checklist.md` |
| Appendix B, Tables A2–A3 | `results/blockC/report*_a13f14.md` |
| Appendix C | `src/jevbench/roles/*/questions.py` |

## Rebuilding the summaries

```bash
uv run python paper/analysis/blockA_analyze.py          # results/blockA/blockA_metrics.json
uv run python paper/analysis/a6_analyze.py              # results/blockA/a6_metrics.json
uv run jevbench c report --tag a13f14                   # results/blockC/report*_a13f14.md
uv run python -m jevbench.analysis.twowiki_subtypes --tag a13f14
```

These read the raw call logs in `runs/`, which are not tracked in git because of their
size (about 1 GB). The summaries are tracked under `results/`, so every figure except 5
and 7 can be redrawn without the logs. `scripts/paid_runs_2026-12-15.sh` lists the paid
runs that produced the final Block C logs.

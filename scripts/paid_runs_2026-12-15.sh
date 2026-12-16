#!/usr/bin/env bash
# Paid API runs made on 15 December 2026 for the paper (final P4/P5 runs and the evidence experiment).
# Run from the repo root: bash scripts/paid_runs_2026-12-15.sh
# About one hour and US$6–12 of API spend. Each step writes its own log under logs/2026-12-15/.
# A step that would exceed its budget cap (BudgetExceeded) stops and the script moves on;
# raise the matching budget_usd in configs/blockC.yaml deliberately and rerun that step.
set -u
mkdir -p logs/2026-12-15
run() {  # run <log name> <command...>
  local name="$1"; shift
  echo "== $(date +%H:%M:%S) $name: $*"
  if "$@" > "logs/2026-12-15/$name.log" 2>&1; then echo "   tamam"; else echo "   HATA (bkz. logs/2026-12-15/$name.log)"; fi
}

# 1) P7/P8 with the pre-registered abstain threshold (tag a13)
run p78_original  uv run jevbench c run --pipelines P7,P8 --generator both --abstain-v2
run p78_hotpotqa  uv run jevbench c run --pipelines P7,P8 --generator both --dataset hotpotqa --abstain-v2
run p78_2wiki     uv run jevbench c run --pipelines P7,P8 --generator both --dataset 2wiki --abstain-v2

# 2) P4/P5 with the gold-protecting filter threshold and the pre-registered abstain threshold (tag a13f14)
run p45_original  uv run jevbench c run --pipelines P4,P5 --generator both --abstain-v2 --filter-v2
run p45_hotpotqa  uv run jevbench c run --pipelines P4,P5 --generator both --dataset hotpotqa --abstain-v2 --filter-v2
run p45_2wiki     uv run jevbench c run --pipelines P4,P5 --generator both --dataset 2wiki --abstain-v2 --filter-v2

# 3) Evidence experiment, G-large on 200 questions (configs/blockC.yaml: evidence.large_questions = 200)
run evidence_2wiki     uv run jevbench c evidence 2wiki
run evidence_hotpotqa  uv run jevbench c evidence hotpotqa

# 4) Reports (no API calls)
run report_a13     uv run jevbench c report --tag a13
run report_a13f14  uv run jevbench c report --tag a13f14

echo "Done. Results: results/blockC/report*_a13*.md, results/blockC/evidence_*.md; logs: logs/2026-12-15/"
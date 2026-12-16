# Filter threshold on the dev sets (pre-registered)

Rule (sha256 1792e98039e9a8e5): highest filter threshold at which at least min_all_gold_kept of the answerable dev questions keep every gold passage that reached the filter; min_all_gold_kept = 95%, grid 0.05–0.95 step 0.05. Scores: Jev filter rows of runs/cx_abstaindev-<setting>-dev-* (logged by `c abstain-dev`).

All-gold kept counts gold that reached the filter; `of pool` also counts gold lost by the rerank cut. Passages and tokens kept are over the answerable questions' filter inputs.

| setting | dev (ans / removed) | old threshold | old all-gold kept | old passages kept | new threshold | new all-gold kept (of pool) | new passages kept | feasible |
|---|---|---:|---:|---:|---:|---|---:|---|
| original | 200 / 75 | 0.3 | 78.9% | 35.5% | 0.1 | 96.0% (76.5%) | 56.6% | yes |
| hotpotqa | 200 / 75 | 0.5 | 97.0% | 63.2% | 0.55 | 96.5% (96.5%) | 59.0% | yes |
| 2wiki | 200 / 75 | 0.5 | 91.5% | 57.2% | 0.35 | 95.5% (95.5%) | 70.0% | yes |

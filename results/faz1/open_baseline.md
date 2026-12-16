# Open decision-model baseline (roadmap 1.1)

## Block B (100 units)

| role | model | quality [95% CI] | $/1k | Δ vs Jev [95% CI] | verdict | Holm p |
|---|---|---|---:|---|---|---:|
| a1_rerank | typesafe/jev-1.14 | 0.937 [0.902, 0.970] | 0.0324 | — | reference | — |
| a1_rerank | cloudflare/clef-flash | 0.947 [0.911, 0.980] | 0.0224 | +0.010 [-0.008, +0.031] | equivalent (±0.05) | 1.000 |
| a1_rerank | cloudflare/clef | 0.938 [0.905, 0.970] | 0.1412 | +0.001 [-0.020, +0.022] | equivalent (±0.05) | 1.000 |
| a2_filter | typesafe/jev-1.14 | 0.708 [0.660, 0.759] | 0.0218 | — | reference | — |
| a2_filter | cloudflare/clef-flash | 0.404 [0.340, 0.470] | 0.0128 | -0.304 [-0.377, -0.231] | Jev better | 0.000 |
| a2_filter | cloudflare/clef | 0.566 [0.522, 0.619] | 0.0810 | -0.141 [-0.203, -0.084] | Jev better | 0.000 |

## Block C, G-large

| test set | pair | EM Jev | EM open | ΔEM open−Jev [95% CI] | all gold kept Jev / open | decision $/1k Jev / open | API $/1k Jev / open | ctx tokens Jev / open | open invalid |
|---|---|---:|---:|---|---|---|---|---|---:|
| original | P3_vs_P3-open | 0.670 | 0.600 | -0.070 [-0.150, +0.000] | 92.0% / 84.0% | 0.140 / 0.129 | 3.79 / 3.86 | 1149 / 1172 | 0.0% |
| original | P4_vs_P4-open | 0.640 | 0.330 | -0.310 [-0.410, -0.210] | 74.0% / 15.0% | 0.315 / 0.232 | 1.63 / 1.22 | 334 / 199 | 0.0% |
| hotpotqa | P3_vs_P3-open | 0.633 | 0.633 | +0.000 [-0.030, +0.030] | 100.0% / 100.0% | 0.140 / 0.129 | 4.53 / 4.52 | 1383 / 1383 | 0.0% |
| hotpotqa | P4_vs_P4-open | 0.643 | 0.343 | -0.300 [-0.357, -0.247] | 96.0% / 13.3% | 0.404 / 0.292 | 2.93 / 1.02 | 741 / 127 | 0.0% |
| 2wiki | P3_vs_P3-open | 0.577 | 0.600 | +0.023 [-0.013, +0.060] | 100.0% / 100.0% | 0.119 / 0.110 | 3.19 / 3.18 | 879 / 879 | 0.0% |
| 2wiki | P4_vs_P4-open | 0.540 | 0.040 | -0.500 [-0.557, -0.440] | 92.0% / 2.7% | 0.361 / 0.255 | 2.38 / 0.84 | 531 / 64 | 0.0% |

## Filter separation (threshold-free)

AUROC of P(needed) for supporting vs other passages, answerable questions. The original set uses the standard filter prompt, the expansion sets the bridge prompt.

| set / pipeline | passages | AUROC | median P gold | median P other | gold with P ≥ 0.5 |
|---|---:|---:|---:|---:|---:|
| original/P4 | 800 | 0.904 | 0.700 | 0.070 | 74.3% |
| original/P4-open | 800 | 0.790 | 0.301 | 0.165 | 26.1% |
| hotpotqa/P4 | 3000 | 0.885 | 0.910 | 0.540 | 98.0% |
| hotpotqa/P4-open | 3000 | 0.829 | 0.376 | 0.140 | 41.8% |
| 2wiki/P4 | 3000 | 0.921 | 0.900 | 0.410 | 96.6% |
| 2wiki/P4-open | 3000 | 0.819 | 0.217 | 0.109 | 11.4% |

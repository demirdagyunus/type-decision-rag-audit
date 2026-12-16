# Paper tables (Faz 1–2)

Every table below is copied from the report named above it; the numbers come from the JSON field listed there. Copy numbers into the paper from the JSON, not from this page.

## 1.1 Open decision-model baseline

Report: `results/faz1/open_baseline.md` · JSON: `results/faz1/open_baseline.json`
 · Fields: `block_b.<role>.<model>.{quality,ci95,vs_jev}; block_c.<set>.<pair>.{jev,open,em_open_minus_jev}`

### Open decision-model baseline (roadmap 1.1)

#### Block B (100 units)

| role | model | quality [95% CI] | $/1k | Δ vs Jev [95% CI] | verdict | Holm p |
|---|---|---|---:|---|---|---:|
| a1_rerank | typesafe/jev-1.14 | 0.937 [0.902, 0.970] | 0.0324 | — | reference | — |
| a1_rerank | cloudflare/clef-flash | 0.947 [0.911, 0.980] | 0.0224 | +0.010 [-0.008, +0.031] | equivalent (±0.05) | 1.000 |
| a1_rerank | cloudflare/clef | 0.938 [0.905, 0.970] | 0.1412 | +0.001 [-0.020, +0.022] | equivalent (±0.05) | 1.000 |
| a2_filter | typesafe/jev-1.14 | 0.708 [0.660, 0.759] | 0.0218 | — | reference | — |
| a2_filter | cloudflare/clef-flash | 0.404 [0.340, 0.470] | 0.0128 | -0.304 [-0.377, -0.231] | Jev better | 0.000 |
| a2_filter | cloudflare/clef | 0.566 [0.522, 0.619] | 0.0810 | -0.141 [-0.203, -0.084] | Jev better | 0.000 |

#### Block C, G-large

| test set | pair | EM Jev | EM open | ΔEM open−Jev [95% CI] | all gold kept Jev / open | decision $/1k Jev / open | API $/1k Jev / open | ctx tokens Jev / open | open invalid |
|---|---|---:|---:|---|---|---|---|---|---:|
| original | P3_vs_P3-open | 0.670 | 0.600 | -0.070 [-0.150, +0.000] | 92.0% / 84.0% | 0.140 / 0.129 | 3.79 / 3.86 | 1149 / 1172 | 0.0% |
| original | P4_vs_P4-open | 0.640 | 0.330 | -0.310 [-0.410, -0.210] | 74.0% / 15.0% | 0.315 / 0.232 | 1.63 / 1.22 | 334 / 199 | 0.0% |
| hotpotqa | P3_vs_P3-open | 0.633 | 0.633 | +0.000 [-0.030, +0.030] | 100.0% / 100.0% | 0.140 / 0.129 | 4.53 / 4.52 | 1383 / 1383 | 0.0% |
| hotpotqa | P4_vs_P4-open | 0.643 | 0.343 | -0.300 [-0.357, -0.247] | 96.0% / 13.3% | 0.404 / 0.292 | 2.93 / 1.02 | 741 / 127 | 0.0% |
| 2wiki | P3_vs_P3-open | 0.577 | 0.600 | +0.023 [-0.013, +0.060] | 100.0% / 100.0% | 0.119 / 0.110 | 3.19 / 3.18 | 879 / 879 | 0.0% |
| 2wiki | P4_vs_P4-open | 0.540 | 0.040 | -0.500 [-0.557, -0.440] | 92.0% / 2.7% | 0.361 / 0.255 | 2.38 / 0.84 | 531 / 64 | 0.0% |

#### Filter separation (threshold-free)

AUROC of P(needed) for supporting vs other passages, answerable questions. The original set uses the standard filter prompt, the expansion sets the bridge prompt.

| set / pipeline | passages | AUROC | median P gold | median P other | gold with P ≥ 0.5 |
|---|---:|---:|---:|---:|---:|
| original/P4 | 800 | 0.904 | 0.700 | 0.070 | 74.3% |
| original/P4-open | 800 | 0.790 | 0.301 | 0.165 | 26.1% |
| hotpotqa/P4 | 3000 | 0.885 | 0.910 | 0.540 | 98.0% |
| hotpotqa/P4-open | 3000 | 0.829 | 0.376 | 0.140 | 41.8% |
| 2wiki/P4 | 3000 | 0.921 | 0.900 | 0.410 | 96.6% |
| 2wiki/P4-open | 3000 | 0.819 | 0.217 | 0.109 | 11.4% |

## 1.2 Block B at 100 units, retries and Holm

Report: `results/blockB/report.md` · JSON: `results/blockB/comparisons.json`
 · Fields: `<role>.quality.<model>.{quality,ci95,invalid_first_try,invalid_after_retry}; <role>.vs_jev[].{diff,p_value,p_holm}`

### Block B — Jev vs LLM

V1 is the head-to-head comparison. Every model, Jev included, runs live on the same items. Quality counts invalid or failed outputs as wrong; the 95% CI resamples whole units (queries for a1/a2, answers for a5, examples otherwise) and recomputes the same metric. ECE and Brier are blank where the model returned no probabilities. An invalid first answer from an LLM was asked once more (variant V1-retry); `invalid` is after that retry, `invalid 1st try` before it.

#### a1_rerank

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 100 | 0.895 | 0.844–0.939 | — | — | — | 1016/1557 | 0.1070 | 3.5% | 3.6% |
| anthropic/claude-opus-5.5 | 100 | 0.920 | 0.878–0.957 | — | — | — | 1696/3231 | 4.1811 | 0.5% | 4.4% |
| anthropic/claude-sonnet-5.5 | 100 | 0.925 | 0.889–0.960 | — | — | — | 1424/2714 | 2.0806 | 0.0% | 1.1% |
| cloudflare/clef | 100 | 0.938 | 0.905–0.970 | — | — | 0.079 | 320/561 | 0.1412 | 0.0% | 0.0% |
| cloudflare/clef-flash | 100 | 0.947 | 0.911–0.980 | — | — | 0.026 | 265/475 | 0.0224 | 0.0% | 0.0% |
| meta-llama/llama-3.3-70b-instruct | 100 | 0.901 | 0.865–0.939 | — | — | 0.115 | 1314/3038 | 0.1020 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 100 | 0.901 | 0.863–0.942 | — | — | — | 827/1210 | 0.1212 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 100 | 0.865 | 0.811–0.916 | — | — | 0.150 | 515/674 | 0.2859 | 0.0% | 0.0% |
| qwen/qwen3-14b | 100 | 0.916 | 0.877–0.954 | — | — | 0.098 | 979/1380 | 0.0532 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 100 | 0.908 | 0.869–0.945 | — | — | — | 677/13835 | 0.0537 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 100 | 0.937 | 0.902–0.970 | — | — | 0.085 | 302/553 | 0.0324 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 100 | 0.895 / 0.937 | -0.042 (-0.087, -0.001) | (-0.079, -0.005) | 0.064 | Jev better | 0.061 | 1.000 | n.s. | — |
| anthropic/claude-opus-5.5 | 100 | 0.920 / 0.937 | -0.017 (-0.056, +0.019) | (-0.049, +0.014) | 0.053 | equivalent (±0.05) | 0.370 | 1.000 | n.s. | — |
| anthropic/claude-sonnet-5.5 | 100 | 0.925 / 0.937 | -0.012 (-0.042, +0.018) | (-0.038, +0.014) | 0.045 | equivalent (±0.05) | 0.448 | 1.000 | n.s. | — |
| cloudflare/clef | 100 | 0.938 / 0.937 | +0.001 (-0.020, +0.022) | (-0.017, +0.018) | 0.030 | equivalent (±0.05) | 0.951 | 1.000 | n.s. | — |
| cloudflare/clef-flash | 100 | 0.947 / 0.937 | +0.010 (-0.008, +0.031) | (-0.005, +0.028) | 0.028 | equivalent (±0.05) | 0.315 | 1.000 | n.s. | — |
| meta-llama/llama-3.3-70b-instruct | 100 | 0.901 / 0.937 | -0.036 (-0.069, -0.005) | (-0.063, -0.009) | 0.046 | Jev better | 0.028 | 0.691 | n.s. | — |
| openai/gpt-5.4-nano | 100 | 0.901 / 0.937 | -0.036 (-0.072, -0.001) | (-0.067, -0.005) | 0.051 | Jev better | 0.048 | 1.000 | n.s. | — |
| openai/gpt-oss-120b | 100 | 0.865 / 0.937 | -0.072 (-0.113, -0.035) | (-0.108, -0.041) | 0.057 | Jev better | 0.000 | 0.012 | significant | — |
| qwen/qwen3-14b | 100 | 0.916 / 0.937 | -0.021 (-0.046, +0.004) | (-0.042, -0.001) | 0.036 | equivalent (±0.05) | 0.098 | 1.000 | n.s. | — |
| qwen/qwen3-30b-a3b-instruct-2507 | 100 | 0.908 / 0.937 | -0.029 (-0.070, +0.008) | (-0.062, +0.002) | 0.055 | inconclusive | 0.129 | 1.000 | n.s. | — |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.895 | 0.1070 | 1557 |
| anthropic/claude-opus-5.5 | V1 | 0.920 | 4.1811 | 3231 |
| anthropic/claude-sonnet-5.5 | V1 | 0.925 | 2.0806 | 2714 |
| cloudflare/clef | V1 | 0.938 | 0.1412 | 561 |
| cloudflare/clef-flash | V1 | 0.947 | 0.0224 | 475 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.901 | 0.1020 | 3038 |
| openai/gpt-5.4-nano | V1 | 0.901 | 0.1212 | 1210 |
| openai/gpt-oss-120b | V1 | 0.865 | 0.2859 | 674 |
| qwen/qwen3-14b | V1 | 0.916 | 0.0532 | 1380 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.908 | 0.0537 | 13835 |
| typesafe/jev-1.14 | V1 | 0.937 | 0.0324 | 553 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0324/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0224/1k (1x); its verdict is **equivalent (±0.05)**, Δ +0.010, MDD 0.028.

#### a2_filter

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 100 | 0.629 | 0.582–0.681 | 0.163 | 0.163 | — | 949/1269 | 0.0653 | 0.0% | 0.0% |
| anthropic/claude-opus-5.5 | 100 | 0.749 | 0.694–0.808 | 0.130 | 0.130 | — | 1611/4837 | 3.3442 | 0.0% | 0.0% |
| anthropic/claude-sonnet-5.5 | 100 | 0.697 | 0.651–0.753 | 0.164 | 0.164 | — | 1280/3440 | 1.4993 | 0.0% | 0.0% |
| cloudflare/clef | 100 | 0.566 | 0.522–0.619 | 0.273 | 0.203 | 0.200 | 321/609 | 0.0810 | 0.0% | 0.0% |
| cloudflare/clef-flash | 100 | 0.404 | 0.340–0.470 | 0.061 | 0.132 | 0.085 | 267/567 | 0.0128 | 0.0% | 0.0% |
| meta-llama/llama-3.3-70b-instruct | 100 | 0.583 | 0.525–0.644 | 0.143 | 0.148 | 0.075 | 2828/9205 | 0.0552 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 100 | 0.451 | 0.397–0.511 | 0.200 | 0.200 | — | 832/1260 | 0.0769 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 100 | 0.498 | 0.438–0.556 | 0.159 | 0.159 | 0.096 | 518/680 | 0.2111 | 0.0% | 0.0% |
| qwen/qwen3-14b | 100 | 0.562 | 0.513–0.613 | 0.187 | 0.186 | 0.093 | 675/1084 | 0.0299 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 100 | 0.502 | 0.454–0.561 | 0.244 | 0.244 | — | 641/8385 | 0.0309 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 100 | 0.708 | 0.660–0.759 | 0.081 | 0.099 | 0.045 | 332/690 | 0.0218 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 100 | 0.629 / 0.708 | -0.079 (-0.134, -0.029) | (-0.124, -0.036) | 0.076 | Jev better | 0.003 | 0.100 | n.s. | 82/43 (χ² 11.55) |
| anthropic/claude-opus-5.5 | 100 | 0.749 / 0.708 | +0.041 (-0.014, +0.098) | (-0.004, +0.090) | 0.081 | inconclusive | 0.146 | 1.000 | n.s. | 73/67 (χ² 0.18) |
| anthropic/claude-sonnet-5.5 | 100 | 0.697 / 0.708 | -0.010 (-0.070, +0.046) | (-0.060, +0.038) | 0.082 | inconclusive | 0.726 | 1.000 | n.s. | 98/58 (χ² 9.75) |
| cloudflare/clef | 100 | 0.566 / 0.708 | -0.141 (-0.203, -0.084) | (-0.192, -0.092) | 0.085 | Jev better | 0.000 | 0.000 | significant | 198/43 (χ² 98.41) |
| cloudflare/clef-flash | 100 | 0.404 / 0.708 | -0.304 (-0.377, -0.231) | (-0.365, -0.243) | 0.107 | Jev better | 0.000 | 0.000 | significant | 99/46 (χ² 18.65) |
| meta-llama/llama-3.3-70b-instruct | 100 | 0.583 / 0.708 | -0.125 (-0.187, -0.062) | (-0.180, -0.071) | 0.093 | Jev better | 0.000 | 0.007 | significant | 85/50 (χ² 8.56) |
| openai/gpt-5.4-nano | 100 | 0.451 / 0.708 | -0.257 (-0.326, -0.193) | (-0.312, -0.203) | 0.096 | Jev better | 0.000 | 0.000 | significant | 126/50 (χ² 31.96) |
| openai/gpt-oss-120b | 100 | 0.498 / 0.708 | -0.209 (-0.280, -0.146) | (-0.268, -0.152) | 0.098 | Jev better | 0.000 | 0.000 | significant | 85/54 (χ² 6.47) |
| qwen/qwen3-14b | 100 | 0.562 / 0.708 | -0.145 (-0.207, -0.090) | (-0.195, -0.100) | 0.084 | Jev better | 0.000 | 0.000 | significant | 120/48 (χ² 30.01) |
| qwen/qwen3-30b-a3b-instruct-2507 | 100 | 0.502 / 0.708 | -0.206 (-0.270, -0.140) | (-0.262, -0.148) | 0.095 | Jev better | 0.000 | 0.000 | significant | 160/40 (χ² 70.81) |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.629 | 0.0653 | 1269 |
| anthropic/claude-opus-5.5 | V1 | 0.749 | 3.3442 | 4837 |
| anthropic/claude-sonnet-5.5 | V1 | 0.697 | 1.4993 | 3440 |
| cloudflare/clef | V1 | 0.566 | 0.0810 | 609 |
| cloudflare/clef-flash | V1 | 0.404 | 0.0128 | 567 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.583 | 0.0552 | 9205 |
| openai/gpt-5.4-nano | V1 | 0.451 | 0.0769 | 1260 |
| openai/gpt-oss-120b | V1 | 0.498 | 0.2111 | 680 |
| qwen/qwen3-14b | V1 | 0.562 | 0.0299 | 1084 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.502 | 0.0309 | 8385 |
| typesafe/jev-1.14 | V1 | 0.708 | 0.0218 | 690 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0218/1k. The cheapest LLM not significantly worse is anthropic/claude-sonnet-5.5 at $1.4993/1k (69x); its verdict is **inconclusive**, Δ -0.010, MDD 0.082.

#### a3a

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 200 | 0.707 | 0.643–0.768 | 0.390 | 0.390 | — | 1018/1349 | 0.0396 | 0.0% | 0.0% |
| anthropic/claude-opus-5.5 | 200 | 0.751 | 0.690–0.807 | 0.345 | 0.345 | — | 1562/3806 | 1.7976 | 0.0% | 0.0% |
| anthropic/claude-sonnet-5.5 | 200 | 0.587 | 0.511–0.656 | 0.500 | 0.500 | — | 1201/1712 | 0.8040 | 0.0% | 0.0% |
| cloudflare/clef | 200 | 0.718 | 0.657–0.774 | 0.264 | 0.233 | 0.266 | 352/777 | 0.0418 | 0.0% | 0.0% |
| cloudflare/clef-flash | 200 | 0.830 | 0.787–0.872 | 0.144 | 0.186 | 0.159 | 265/557 | 0.0066 | 0.0% | 0.0% |
| meta-llama/llama-3.3-70b-instruct | 200 | 0.487 | 0.402–0.567 | 0.562 | 0.546 | 0.337 | 1086/3551 | 0.0241 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 200 | 0.627 | 0.555–0.696 | 0.470 | 0.470 | — | 952/1340 | 0.0452 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 200 | 0.777 | 0.717–0.825 | 0.325 | 0.325 | — | 1585/2899 | 0.0170 | 0.0% | 0.0% |
| qwen/qwen3-14b | 200 | 0.669 | 0.605–0.729 | 0.427 | 0.419 | 0.243 | 517/1042 | 0.0124 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 200 | 0.753 | 0.700–0.806 | 0.360 | 0.360 | — | 794/1579 | 0.0134 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 200 | 0.744 | 0.686–0.797 | 0.271 | 0.242 | 0.282 | 330/574 | 0.0143 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 200 | 0.707 / 0.744 | -0.037 (-0.089, +0.011) | (-0.080, +0.004) | 0.071 | inconclusive | 0.149 | 1.000 | n.s. | 22/17 (χ² 0.41) |
| anthropic/claude-opus-5.5 | 200 | 0.751 / 0.744 | +0.007 (-0.040, +0.055) | (-0.034, +0.048) | 0.069 | equivalent (±0.05) | 0.759 | 1.000 | n.s. | 16/20 (χ² 0.25) |
| anthropic/claude-sonnet-5.5 | 200 | 0.587 / 0.744 | -0.157 (-0.226, -0.099) | (-0.214, -0.105) | 0.092 | Jev better | 0.000 | 0.000 | significant | 39/12 (χ² 13.25) |
| cloudflare/clef | 200 | 0.718 / 0.744 | -0.026 (-0.074, +0.022) | (-0.066, +0.015) | 0.069 | inconclusive | 0.296 | 1.000 | n.s. | 21/14 (χ² 1.03) |
| cloudflare/clef-flash | 200 | 0.830 / 0.744 | +0.086 (+0.037, +0.140) | (+0.042, +0.129) | 0.073 | model better | 0.001 | 0.034 | significant | 19/36 (χ² 4.65) |
| meta-llama/llama-3.3-70b-instruct | 200 | 0.487 / 0.744 | -0.257 (-0.334, -0.190) | (-0.321, -0.198) | 0.106 | Jev better | 0.000 | 0.000 | significant | 54/11 (χ² 27.14) |
| openai/gpt-5.4-nano | 200 | 0.627 / 0.744 | -0.117 (-0.186, -0.052) | (-0.170, -0.066) | 0.091 | Jev better | 0.000 | 0.011 | significant | 37/16 (χ² 7.55) |
| openai/gpt-oss-120b | 200 | 0.777 / 0.744 | +0.033 (-0.014, +0.080) | (-0.005, +0.072) | 0.063 | inconclusive | 0.156 | 1.000 | n.s. | 11/19 (χ² 1.63) |
| qwen/qwen3-14b | 200 | 0.669 / 0.744 | -0.075 (-0.134, -0.022) | (-0.123, -0.031) | 0.078 | Jev better | 0.007 | 0.181 | n.s. | 29/13 (χ² 5.36) |
| qwen/qwen3-30b-a3b-instruct-2507 | 200 | 0.753 / 0.744 | +0.010 (-0.036, +0.054) | (-0.027, +0.045) | 0.063 | equivalent (±0.05) | 0.666 | 1.000 | n.s. | 16/17 (χ² 0.00) |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.707 | 0.0396 | 1349 |
| anthropic/claude-opus-5.5 | V1 | 0.751 | 1.7976 | 3806 |
| anthropic/claude-sonnet-5.5 | V1 | 0.587 | 0.8040 | 1712 |
| cloudflare/clef | V1 | 0.718 | 0.0418 | 777 |
| cloudflare/clef-flash | V1 | 0.830 | 0.0066 | 557 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.487 | 0.0241 | 3551 |
| openai/gpt-5.4-nano | V1 | 0.627 | 0.0452 | 1340 |
| openai/gpt-oss-120b | V1 | 0.777 | 0.0170 | 2899 |
| qwen/qwen3-14b | V1 | 0.669 | 0.0124 | 1042 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.753 | 0.0134 | 1579 |
| typesafe/jev-1.14 | V1 | 0.744 | 0.0143 | 574 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0143/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0066/1k (0x); its verdict is **model better**, Δ +0.086, MDD 0.073.

#### a3b

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 200 | 0.885 | 0.854–0.919 | — | — | — | 979/1368 | 0.0399 | 0.0% | 0.0% |
| anthropic/claude-opus-5.5 | 200 | 0.909 | 0.881–0.941 | — | — | — | 1415/2523 | 1.6464 | 0.0% | 0.0% |
| anthropic/claude-sonnet-5.5 | 200 | 0.910 | 0.880–0.939 | — | — | — | 1216/1753 | 0.8086 | 0.0% | 0.0% |
| cloudflare/clef | 200 | 0.777 | 0.734–0.822 | — | — | 0.104 | 338/647 | 0.0396 | 0.0% | 0.0% |
| cloudflare/clef-flash | 200 | 0.666 | 0.617–0.719 | — | — | 0.153 | 244/490 | 0.0063 | 0.0% | 0.0% |
| meta-llama/llama-3.3-70b-instruct | 200 | 0.490 | 0.443–0.537 | — | — | 0.000 | 994/3482 | 0.0228 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 200 | 0.653 | 0.608–0.706 | — | — | — | 952/1321 | 0.0422 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 200 | 0.801 | 0.759–0.846 | — | — | — | 1460/2448 | 0.0179 | 0.0% | 0.0% |
| qwen/qwen3-14b | 200 | 0.480 | 0.429–0.529 | — | — | 0.000 | 517/821 | 0.0117 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 200 | 0.544 | 0.492–0.599 | — | — | — | 625/5359 | 0.0128 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 200 | 0.788 | 0.742–0.828 | — | — | 0.071 | 341/570 | 0.0148 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 200 | 0.885 / 0.788 | +0.097 (+0.051, +0.145) | (+0.058, +0.137) | 0.066 | model better | 0.000 | 0.001 | significant | 10/28 (χ² 7.61) |
| anthropic/claude-opus-5.5 | 200 | 0.909 / 0.788 | +0.122 (+0.084, +0.161) | (+0.090, +0.156) | 0.056 | model better | 0.000 | 0.000 | significant | 2/25 (χ² 17.93) |
| anthropic/claude-sonnet-5.5 | 200 | 0.910 / 0.788 | +0.122 (+0.085, +0.158) | (+0.093, +0.152) | 0.052 | model better | 0.000 | 0.000 | significant | 0/23 (χ² 21.04) |
| cloudflare/clef | 200 | 0.777 / 0.788 | -0.010 (-0.050, +0.030) | (-0.044, +0.022) | 0.058 | equivalent (±0.05) | 0.629 | 1.000 | n.s. | 13/11 (χ² 0.04) |
| cloudflare/clef-flash | 200 | 0.666 / 0.788 | -0.122 (-0.170, -0.074) | (-0.163, -0.079) | 0.070 | Jev better | 0.000 | 0.000 | significant | 28/8 (χ² 10.03) |
| meta-llama/llama-3.3-70b-instruct | 200 | 0.490 / 0.788 | -0.298 (-0.345, -0.248) | (-0.338, -0.256) | 0.072 | Jev better | 0.000 | 0.000 | significant | 45/2 (χ² 37.53) |
| openai/gpt-5.4-nano | 200 | 0.653 / 0.788 | -0.135 (-0.184, -0.081) | (-0.177, -0.089) | 0.075 | Jev better | 0.000 | 0.000 | significant | 35/10 (χ² 12.80) |
| openai/gpt-oss-120b | 200 | 0.801 / 0.788 | +0.013 (-0.024, +0.052) | (-0.016, +0.047) | 0.056 | equivalent (±0.05) | 0.482 | 1.000 | n.s. | 11/13 (χ² 0.04) |
| qwen/qwen3-14b | 200 | 0.480 / 0.788 | -0.308 (-0.360, -0.252) | (-0.352, -0.261) | 0.076 | Jev better | 0.000 | 0.000 | significant | 48/2 (χ² 40.50) |
| qwen/qwen3-30b-a3b-instruct-2507 | 200 | 0.544 / 0.788 | -0.244 (-0.296, -0.190) | (-0.287, -0.199) | 0.078 | Jev better | 0.000 | 0.000 | significant | 41/4 (χ² 28.80) |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.885 | 0.0399 | 1368 |
| anthropic/claude-opus-5.5 | V1 | 0.909 | 1.6464 | 2523 |
| anthropic/claude-sonnet-5.5 | V1 | 0.910 | 0.8086 | 1753 |
| cloudflare/clef | V1 | 0.777 | 0.0396 | 647 |
| cloudflare/clef-flash | V1 | 0.666 | 0.0063 | 490 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.490 | 0.0228 | 3482 |
| openai/gpt-5.4-nano | V1 | 0.653 | 0.0422 | 1321 |
| openai/gpt-oss-120b | V1 | 0.801 | 0.0179 | 2448 |
| qwen/qwen3-14b | V1 | 0.480 | 0.0117 | 821 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.544 | 0.0128 | 5359 |
| typesafe/jev-1.14 | V1 | 0.788 | 0.0148 | 570 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0148/1k. The cheapest LLM not significantly worse is openai/gpt-oss-120b at $0.0179/1k (1x); its verdict is **equivalent (±0.05)**, Δ +0.013, MDD 0.056.

#### a4_abstention

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 150 | 0.716 | 0.633–0.799 | 0.287 | 0.287 | — | 1085/1593 | 0.1222 | 0.0% | 0.0% |
| anthropic/claude-opus-5.5 | 150 | 0.897 | 0.835–0.950 | 0.100 | 0.100 | — | 1680/4752 | 5.3900 | 0.0% | 0.0% |
| anthropic/claude-sonnet-5.5 | 150 | 0.847 | 0.775–0.905 | 0.147 | 0.147 | — | 1364/1860 | 2.4561 | 0.0% | 0.0% |
| cloudflare/clef | 150 | 0.902 | 0.826–0.961 | 0.123 | 0.132 | 0.085 | 440/822 | 0.1646 | 0.0% | 0.0% |
| cloudflare/clef-flash | 150 | 0.886 | 0.803–0.954 | 0.153 | 0.150 | 0.094 | 500/775 | 0.0261 | 0.0% | 0.0% |
| meta-llama/llama-3.3-70b-instruct | 150 | 0.857 | 0.775–0.926 | 0.183 | 0.177 | 0.093 | 1568/8644 | 0.1286 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 150 | 0.665 | 0.575–0.760 | 0.320 | 0.320 | — | 1036/1454 | 0.1499 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 150 | 0.767 | 0.683–0.848 | 0.187 | 0.187 | — | 1794/3308 | 0.0357 | 0.0% | 0.0% |
| qwen/qwen3-14b | 150 | 0.823 | 0.734–0.904 | 0.256 | 0.248 | 0.135 | 999/2485 | 0.0679 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 150 | 0.697 | 0.616–0.774 | 0.287 | 0.287 | — | 827/1337 | 0.0689 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 150 | 0.829 | 0.743–0.907 | 0.131 | 0.147 | 0.124 | 370/561 | 0.0381 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 150 | 0.716 / 0.829 | -0.113 (-0.183, -0.033) | (-0.172, -0.050) | 0.108 | Jev better | 0.004 | 0.112 | n.s. | 32/15 (χ² 5.45) |
| anthropic/claude-opus-5.5 | 150 | 0.897 / 0.829 | +0.068 (-0.010, +0.155) | (+0.003, +0.137) | 0.115 | inconclusive | 0.104 | 1.000 | n.s. | 4/15 (χ² 5.26) |
| anthropic/claude-sonnet-5.5 | 150 | 0.847 / 0.829 | +0.018 (-0.052, +0.093) | (-0.042, +0.077) | 0.101 | inconclusive | 0.640 | 1.000 | n.s. | 5/9 (χ² 0.64) |
| cloudflare/clef | 150 | 0.902 / 0.829 | +0.074 (+0.012, +0.140) | (+0.022, +0.128) | 0.090 | model better | 0.024 | 0.634 | n.s. | 11/9 (χ² 0.05) |
| cloudflare/clef-flash | 150 | 0.886 / 0.829 | +0.057 (+0.001, +0.125) | (+0.009, +0.112) | 0.089 | model better | 0.072 | 1.000 | n.s. | 14/6 (χ² 2.45) |
| meta-llama/llama-3.3-70b-instruct | 150 | 0.857 / 0.829 | +0.028 (-0.033, +0.092) | (-0.023, +0.081) | 0.091 | inconclusive | 0.391 | 1.000 | n.s. | 10/7 (χ² 0.24) |
| openai/gpt-5.4-nano | 150 | 0.665 / 0.829 | -0.163 (-0.253, -0.062) | (-0.241, -0.079) | 0.134 | Jev better | 0.001 | 0.025 | significant | 36/14 (χ² 8.82) |
| openai/gpt-oss-120b | 150 | 0.767 / 0.829 | -0.062 (-0.125, -0.003) | (-0.113, -0.013) | 0.085 | Jev better | 0.040 | 0.921 | n.s. | 6/4 (χ² 0.10) |
| qwen/qwen3-14b | 150 | 0.823 / 0.829 | -0.006 (-0.074, +0.062) | (-0.061, +0.051) | 0.098 | inconclusive | 0.862 | 1.000 | n.s. | 20/6 (χ² 6.50) |
| qwen/qwen3-30b-a3b-instruct-2507 | 150 | 0.697 / 0.829 | -0.131 (-0.216, -0.056) | (-0.203, -0.066) | 0.116 | Jev better | 0.001 | 0.043 | significant | 22/5 (χ² 9.48) |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.716 | 0.1222 | 1593 |
| anthropic/claude-opus-5.5 | V1 | 0.897 | 5.3900 | 4752 |
| anthropic/claude-sonnet-5.5 | V1 | 0.847 | 2.4561 | 1860 |
| cloudflare/clef | V1 | 0.902 | 0.1646 | 822 |
| cloudflare/clef-flash | V1 | 0.886 | 0.0261 | 775 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.857 | 0.1286 | 8644 |
| openai/gpt-5.4-nano | V1 | 0.665 | 0.1499 | 1454 |
| openai/gpt-oss-120b | V1 | 0.767 | 0.0357 | 3308 |
| qwen/qwen3-14b | V1 | 0.823 | 0.0679 | 2485 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.697 | 0.0689 | 1337 |
| typesafe/jev-1.14 | V1 | 0.829 | 0.0381 | 561 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0381/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0261/1k (1x); its verdict is **model better**, Δ +0.057, MDD 0.089.

#### a5_groundedness

##### V1 comparison

| model | units | quality | 95% CI | ECE | Brier | AURC | p50/p95 ms | $/1k | invalid | invalid 1st try |
|---|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 50 | 0.371 | 0.269–0.468 | 0.268 | 0.268 | — | 1075/1572 | 0.1521 | 0.0% | 0.0% |
| anthropic/claude-opus-5.5 | 50 | 0.467 | 0.356–0.561 | 0.178 | 0.178 | — | 1467/4356 | 6.3659 | 0.3% | 0.3% |
| anthropic/claude-sonnet-5.5 | 50 | 0.424 | 0.318–0.511 | 0.212 | 0.212 | — | 1305/2030 | 3.0617 | 0.3% | 0.3% |
| meta-llama/llama-3.3-70b-instruct | 50 | 0.495 | 0.379–0.591 | 0.130 | 0.127 | 0.059 | 1032/1349 | 0.1244 | 0.0% | 0.0% |
| openai/gpt-5.4-nano | 50 | 0.412 | 0.304–0.503 | 0.217 | 0.217 | — | 979/1425 | 0.1799 | 0.0% | 0.0% |
| openai/gpt-oss-120b | 50 | 0.568 | 0.458–0.667 | 0.115 | 0.115 | — | 1853/3427 | 0.0428 | 0.0% | 0.0% |
| qwen/qwen3-14b | 50 | 0.507 | 0.353–0.645 | 0.107 | 0.103 | 0.051 | 854/1515 | 0.0874 | 0.0% | 0.0% |
| qwen/qwen3-30b-a3b-instruct-2507 | 50 | 0.566 | 0.412–0.688 | 0.065 | 0.065 | — | 551/926 | 0.0880 | 0.0% | 0.0% |
| typesafe/jev-1.14 | 50 | 0.239 | 0.139–0.328 | 0.205 | 0.169 | 0.113 | 1101/4841 | 0.0378 | 0.0% | 0.0% |

##### Paired against Jev

Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% interval inside ±0.05. MDD is the smallest difference this sample detects with 80% power. p is two-sided, from the bootstrap standard error (normal approximation); Holm adjusts it over all 58 comparisons of the report. The verdict column is unadjusted; `Holm` says whether the difference survives.

| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | McNemar only Jev/only model |
|---|---:|---|---|---|---:|---|---:|---:|---|---|
| anthropic/claude-haiku-5.5 | 50 | 0.371 / 0.239 | +0.132 (+0.015, +0.240) | (+0.031, +0.229) | 0.166 | model better | 0.028 | 0.691 | n.s. | 55/49 (χ² 0.24) |
| anthropic/claude-opus-5.5 | 50 | 0.467 / 0.239 | +0.227 (+0.103, +0.343) | (+0.125, +0.324) | 0.169 | model better | 0.000 | 0.007 | significant | 40/65 (χ² 5.49) |
| anthropic/claude-sonnet-5.5 | 50 | 0.424 / 0.239 | +0.185 (+0.074, +0.283) | (+0.089, +0.270) | 0.154 | model better | 0.001 | 0.029 | significant | 47/60 (χ² 1.35) |
| meta-llama/llama-3.3-70b-instruct | 50 | 0.495 / 0.239 | +0.256 (+0.144, +0.360) | (+0.162, +0.344) | 0.155 | model better | 0.000 | 0.000 | significant | 20/60 (χ² 19.01) |
| openai/gpt-5.4-nano | 50 | 0.412 / 0.239 | +0.173 (+0.063, +0.270) | (+0.080, +0.256) | 0.150 | model better | 0.001 | 0.043 | significant | 41/53 (χ² 1.29) |
| openai/gpt-oss-120b | 50 | 0.568 / 0.239 | +0.329 (+0.212, +0.435) | (+0.232, +0.417) | 0.157 | model better | 0.000 | 0.000 | significant | 17/65 (χ² 26.94) |
| qwen/qwen3-14b | 50 | 0.507 / 0.239 | +0.267 (+0.119, +0.414) | (+0.145, +0.390) | 0.212 | model better | 0.000 | 0.013 | significant | 13/65 (χ² 33.35) |
| qwen/qwen3-30b-a3b-instruct-2507 | 50 | 0.566 / 0.239 | +0.327 (+0.147, +0.494) | (+0.182, +0.468) | 0.244 | model better | 0.000 | 0.007 | significant | 11/77 (χ² 48.01) |

##### Variants

| model | variant | quality | $/1k | p95 ms |
|---|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | V1 | 0.371 | 0.1521 | 1572 |
| anthropic/claude-opus-5.5 | V1 | 0.467 | 6.3659 | 4356 |
| anthropic/claude-sonnet-5.5 | V1 | 0.424 | 3.0617 | 2030 |
| meta-llama/llama-3.3-70b-instruct | V1 | 0.495 | 0.1244 | 1349 |
| openai/gpt-5.4-nano | V1 | 0.412 | 0.1799 | 1425 |
| openai/gpt-oss-120b | V1 | 0.568 | 0.0428 | 3427 |
| qwen/qwen3-14b | V1 | 0.507 | 0.0874 | 1515 |
| qwen/qwen3-30b-a3b-instruct-2507 | V1 | 0.566 | 0.0880 | 926 |
| typesafe/jev-1.14 | V1 | 0.239 | 0.0378 | 4841 |

##### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0378/1k. The cheapest LLM not significantly worse is openai/gpt-oss-120b at $0.0428/1k (1x); its verdict is **model better**, Δ +0.329, MDD 0.157.


## 1.3 Abstain threshold on the new dev sets

Report: `results/faz1/abstain_v2_dev.md` · JSON: `results/faz1/abstain_v2_dev.json`
 · Fields: `settings.<setting>.{chosen,old_point}`

### Abstain threshold on the new dev sets (roadmap 1.3)

Pre-registered rule (sha256 b6ccbf0015ff80fc): highest true abstention with false abstention ≤ 5%, grid 0.0–1.0 step 0.01, ties to the lowest threshold.

| setting | dev (ans / removed) | invalid | old threshold | old false / true abs | new threshold | new false / true abs |
|---|---|---:|---:|---|---:|---|
| original | 200 / 75 | 0 | 0.4 | 24.5% / 94.7% | 0.07 | 4.0% / 60.0% |
| hotpotqa | 200 / 75 | 0 | 0.65 | 15.0% / 98.7% | 0.25 | 4.5% / 92.0% |
| 2wiki | 200 / 75 | 0 | 0.3 | 10.5% / 92.0% | 0.11 | 5.0% / 64.0% |

## 1.3 New thresholds on test, AURC, coverage–risk

Report: `results/faz1/abstain_v2.md` · JSON: `results/faz1/abstain_v2.json`
 · Fields: `threshold_free.<set>/<generator>/<loss>.{e_aurc_jev,e_aurc_jev_ci95,...}; rerun.<set>.rows[]`

### Abstention v2 — new thresholds, AURC and coverage–risk (roadmap 1.3)

Loss: 1 − EM on answerable questions; on gold-removed questions 0 when the generator answers `unknown`, else 1 (`generator` loss). `handoff` loss counts every gold-removed question that is not handed off as an error; `answerable` uses answerable questions only. Confidence: Jev P(sufficient) on the P5 context; answers: P4 on the same context. E-AURC = AURC − oracle AURC (lower is better); random = full-coverage risk − oracle. 95% CIs resample base questions (an answerable item and its gold-removed copy move together).

#### Threshold-free

| test set / generator / loss | n | risk @100% | AURC Jev | E-AURC Jev [95% CI] | E-AURC passage count [95% CI] | E-AURC random |
|---|---:|---:|---:|---|---|---:|
| original/small/generator | 125 | 0.392 | 0.361 | 0.270 [0.196, 0.362] | 0.333 [0.250, 0.408] | 0.301 |
| original/small/handoff | 125 | 0.544 | 0.381 | 0.193 [0.125, 0.273] | 0.288 [0.204, 0.365] | 0.356 |
| original/small/answerable | 100 | 0.430 | 0.350 | 0.238 [0.157, 0.335] | 0.290 [0.193, 0.385] | 0.318 |
| original/large/generator | 125 | 0.376 | 0.271 | 0.188 [0.117, 0.271] | 0.261 [0.188, 0.336] | 0.293 |
| original/large/handoff | 125 | 0.488 | 0.287 | 0.139 [0.078, 0.215] | 0.231 [0.156, 0.312] | 0.341 |
| original/large/answerable | 100 | 0.360 | 0.248 | 0.172 [0.095, 0.267] | 0.209 [0.126, 0.305] | 0.284 |
| hotpotqa/small/generator | 375 | 0.421 | 0.431 | 0.325 [0.275, 0.372] | 0.348 [0.295, 0.400] | 0.316 |
| hotpotqa/small/handoff | 375 | 0.568 | 0.445 | 0.239 [0.197, 0.280] | 0.302 [0.253, 0.345] | 0.362 |
| hotpotqa/small/answerable | 300 | 0.460 | 0.419 | 0.291 [0.239, 0.341] | 0.335 [0.279, 0.389] | 0.332 |
| hotpotqa/large/generator | 375 | 0.357 | 0.331 | 0.258 [0.211, 0.309] | 0.277 [0.228, 0.325] | 0.284 |
| hotpotqa/large/handoff | 375 | 0.485 | 0.344 | 0.200 [0.158, 0.245] | 0.257 [0.211, 0.304] | 0.341 |
| hotpotqa/large/answerable | 300 | 0.357 | 0.314 | 0.241 [0.190, 0.295] | 0.272 [0.216, 0.326] | 0.283 |
| 2wiki/small/generator | 375 | 0.541 | 0.619 | 0.435 [0.385, 0.482] | 0.410 [0.360, 0.455] | 0.357 |
| 2wiki/small/handoff | 375 | 0.701 | 0.637 | 0.296 [0.252, 0.336] | 0.294 [0.247, 0.332] | 0.360 |
| 2wiki/small/answerable | 300 | 0.627 | 0.627 | 0.368 [0.314, 0.417] | 0.349 [0.294, 0.395] | 0.367 |
| 2wiki/large/generator | 375 | 0.419 | 0.290 | 0.186 [0.151, 0.224] | 0.312 [0.262, 0.366] | 0.315 |
| 2wiki/large/handoff | 375 | 0.568 | 0.310 | 0.103 [0.076, 0.136] | 0.249 [0.208, 0.299] | 0.362 |
| 2wiki/large/answerable | 300 | 0.460 | 0.256 | 0.128 [0.093, 0.167] | 0.285 [0.236, 0.344] | 0.332 |

#### Rerun with the dev-chosen thresholds

##### original: abstain below 0.4 (old) → 0.07 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.640 | 0.755 | 0.0% | 0.0% | 1.627 | 1.73 |
| P4 | small | old | 0.570 | 0.711 | 0.0% | 0.0% | 0.356 | 0.46 |
| P5 | large | old | 0.620 | 0.718 | 12.0% | 88.0% | 1.364 | 545.46 |
| P5 | small | old | 0.540 | 0.663 | 12.0% | 88.0% | 0.378 | 544.48 |
| P6 | routed | old | 0.620 | 0.712 | 12.0% | 88.0% | 1.327 | 545.43 |
| P5 | large | new | 0.640 | 0.755 | 4.0% | 56.0% | 1.570 | 289.67 |
| P5 | small | new | 0.570 | 0.711 | 4.0% | 56.0% | 0.384 | 288.48 |
| P6 | routed | new | 0.650 | 0.752 | 4.0% | 56.0% | 1.526 | 289.63 |

##### hotpotqa: abstain below 0.65 (old) → 0.25 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.643 | 0.796 | 0.0% | 0.0% | 2.930 | 3.03 |
| P4 | small | old | 0.540 | 0.717 | 0.0% | 0.0% | 0.487 | 0.59 |
| P5 | large | old | 0.553 | 0.693 | 16.0% | 90.7% | 2.312 | 621.08 |
| P5 | small | old | 0.467 | 0.626 | 16.0% | 90.7% | 0.515 | 619.28 |
| P6 | routed | old | 0.557 | 0.697 | 16.0% | 90.7% | 2.205 | 620.97 |
| P5 | large | new | 0.617 | 0.769 | 5.3% | 80.0% | 2.623 | 408.06 |
| P5 | small | new | 0.513 | 0.690 | 5.3% | 80.0% | 0.526 | 405.96 |
| P6 | routed | new | 0.620 | 0.773 | 5.3% | 80.0% | 2.474 | 407.91 |

##### 2wiki: abstain below 0.3 (old) → 0.11 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.540 | 0.647 | 0.0% | 0.0% | 2.377 | 2.48 |
| P4 | small | old | 0.373 | 0.531 | 0.0% | 0.0% | 0.427 | 0.53 |
| P5 | large | old | 0.530 | 0.630 | 15.7% | 90.7% | 2.049 | 615.48 |
| P5 | small | old | 0.333 | 0.484 | 15.7% | 90.7% | 0.457 | 613.89 |
| P6 | routed | old | 0.510 | 0.613 | 15.7% | 90.7% | 1.788 | 615.22 |
| P5 | large | new | 0.540 | 0.646 | 6.0% | 77.3% | 2.244 | 407.68 |
| P5 | small | new | 0.367 | 0.524 | 6.0% | 77.3% | 0.463 | 405.90 |
| P6 | routed | new | 0.520 | 0.628 | 6.0% | 77.3% | 1.919 | 407.35 |


## 1.4 Task-specific A5 baselines

Report: `results/faz1/a5_baselines.md` · JSON: `results/faz1/a5_baselines.json`
 · Fields: `see the JSON`

### A5 task-specific baselines (roadmap 1.4)

Items: 50 answers / 355 claims (18 hallucinated answers, 30 unsupported claims), the Block B A5 test subset. Positive class = unsupported / hallucinated. Answer = hallucinated when any claim is unsupported. Threshold 0.5 fixed in advance (no tuning on test). 95% CIs resample answers (1000 draws, seed 42); Δ is paired against Jev on the same draws. Jev and LLM rows are re-scored from the Block B V1 logs with invalid outputs counted as wrong; their claim F1 matches results/blockB/report.md.

#### Headline

| system | claim F1 [95% CI] | Δ claim F1 vs Jev [95% CI] | answer F1 [95% CI] | Δ answer F1 vs Jev [95% CI] |
|---|---|---|---|---|
| lettucedetect/span | 0.638 [0.484, 0.765] | +0.398 [+0.261, +0.522] | 0.829 [0.686, 0.933] | +0.135 [-0.005, +0.280] |
| hhem/claim | 0.319 [0.175, 0.439] | +0.080 [-0.069, +0.226] | 0.642 [0.478, 0.774] | -0.052 [-0.162, +0.057] |
| typesafe/jev-1.14 | 0.239 [0.139, 0.328] | — | 0.694 [0.522, 0.821] | — |
| openai/gpt-oss-120b | 0.568 [0.458, 0.667] | +0.329 [+0.212, +0.435] | 0.750 [0.583, 0.875] | +0.056 [-0.012, +0.148] |

#### All systems

| system | kind | claim F1 [95% CI] | P | R | Acc | AUROC | answer F1 [95% CI] | P | R | Acc |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| lettucedetect/span | detector | 0.638 [0.484, 0.765] | 0.564 | 0.733 | 0.930 | 0.857 [0.761, 0.941] | 0.829 [0.686, 0.933] | 0.739 | 0.944 | 0.860 |
| lettucedetect/span-ctx | detector | 0.585 [0.423, 0.707] | 0.543 | 0.633 | 0.924 | 0.805 [0.713, 0.891] | 0.800 [0.636, 0.909] | 0.727 | 0.889 | 0.840 |
| lettucedetect/per-claim | detector | 0.620 [0.456, 0.750] | 0.537 | 0.733 | 0.924 | 0.852 [0.758, 0.935] | 0.829 [0.667, 0.938] | 0.739 | 0.944 | 0.860 |
| hhem/claim | detector | 0.319 [0.175, 0.439] | 0.213 | 0.633 | 0.772 | 0.778 [0.671, 0.866] | 0.642 [0.478, 0.774] | 0.486 | 0.944 | 0.620 |
| hhem/answer | detector | — | — | — | — | — | 0.611 [0.387, 0.788] | 0.611 | 0.611 | 0.720 |
| typesafe/jev-1.14 | jev | 0.239 [0.139, 0.328] | 0.161 | 0.467 | 0.749 | 0.737 [0.649, 0.829] | 0.694 [0.522, 0.821] | 0.548 | 0.944 | 0.700 |
| anthropic/claude-haiku-5.5 | llm | 0.371 [0.269, 0.468] | 0.231 | 0.933 | 0.732 | 0.824 [0.763, 0.879] | 0.621 [0.449, 0.754] | 0.450 | 1.000 | 0.560 |
| anthropic/claude-opus-5.5 | llm | 0.467 [0.356, 0.561] | 0.311 | 0.933 | 0.820 | 0.871 [0.823, 0.919] | 0.720 [0.558, 0.844] | 0.562 | 1.000 | 0.720 |
| anthropic/claude-sonnet-5.5 | llm | 0.424 [0.318, 0.511] | 0.275 | 0.933 | 0.786 | 0.853 [0.801, 0.900] | 0.667 [0.500, 0.800] | 0.500 | 1.000 | 0.640 |
| meta-llama/llama-3.3-70b-instruct | llm | 0.495 [0.379, 0.591] | 0.358 | 0.800 | 0.862 | 0.905 [0.850, 0.953] | 0.783 [0.622, 0.902] | 0.643 | 1.000 | 0.800 |
| openai/gpt-5.4-nano | llm | 0.412 [0.304, 0.503] | 0.267 | 0.900 | 0.783 | 0.836 [0.780, 0.892] | 0.679 [0.518, 0.814] | 0.514 | 1.000 | 0.660 |
| openai/gpt-oss-120b | llm | 0.568 [0.458, 0.667] | 0.415 | 0.900 | 0.885 | 0.892 [0.838, 0.947] | 0.750 [0.583, 0.875] | 0.600 | 1.000 | 0.760 |
| qwen/qwen3-14b | llm | 0.507 [0.353, 0.645] | 0.422 | 0.633 | 0.896 | 0.905 [0.850, 0.954] | 0.789 [0.615, 0.920] | 0.750 | 0.833 | 0.840 |
| qwen/qwen3-30b-a3b-instruct-2507 | llm | 0.566 [0.412, 0.688] | 0.652 | 0.500 | 0.935 | 0.738 [0.660, 0.806] | 0.765 [0.593, 0.905] | 0.812 | 0.722 | 0.840 |

#### Notes

- Headline LettuceDetect mapping is `span`: the whole answer is scored once and a claim is unsupported when a predicted span overlaps its sentence. This is the input the model was trained on (RAGTruth source prompt + full response) and mirrors how the gold claim labels are built from RAGTruth spans. `per-claim` strips each sentence of its neighbours, which the token classifier never saw in training.
- `span-ctx` swaps the RAGTruth prompt for the context string Jev and the LLMs received (for QA and Data2txt that is the JSON-dumped source_info, without the task instruction).
- LettuceDetect was fine-tuned on the RAGTruth train split. These items are RAGTruth test responses, and RAGTruth splits by source (no source_id is in both splits), but the detector is in-domain: same generators, prompts and annotation guidelines. No prompt or threshold was tuned on these items for any row.
- HHEM premise is the same context string Jev saw; hypothesis is the claim sentence (`hhem/claim`) or the whole answer (`hhem/answer`, answer-level only). Threshold 0.5 is the model card's.
- AUROC for LettuceDetect uses the maximum span confidence over a claim (0 when no span overlaps), so it is a coarse ranking; HHEM uses 1 − consistency; LLMs use 1 − P(supported).
- HHEM inputs run past the flan-t5 tokenizer's nominal 512 tokens (transformers warns); HHEM-2.1-open is documented as unbounded-length (T5 relative positions) and its `predict` does not truncate.

#### Models

- lettucedetect: `{"model": "KRLabsOrg/lettucedect-base-modernbert-en-v1", "revision": "bbd77832f52f9bd87546a3924c032467921f5c34", "package_version": "0.2.3", "device": "mps", "max_length": 4096, "answers_truncated": 0, "seconds": 51.5}`
- hhem: `{"model": "vectara/hallucination_evaluation_model", "revision": "de9a5e6ba9ba49531a022dba17e35ffeb2a6fad8", "tokenizer": "google/flan-t5-base", "tokenizer_revision": "7bcac572ce56db69c1ea7c8af255c5d7c9672fc2", "device": "mps", "threshold": 0.5, "premise": "the Block B context string (same as Jev)", "seconds": 40.0}`

## 1.5 Leakage check

Report: `results/leakage/report.md` · JSON: `results/leakage/leakage.json`
 · Fields: `see the JSON`

### Surface-cue leakage check (roadmap 1.5)

Logistic regression on surface features only, 5-fold CV grouped by question (a question and its gold-removed copy share a fold). AUROC for answerable vs gold-removed. `count`/`length` are construction artifacts; `overlap`/`tfidf` drop partly because the evidence is genuinely gone.

#### hotpotqa
P5 context rebuilt from the log; passage count differs from the logged `n_passages` for 0 questions.

##### pool (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.820 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.820 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 10.000 | 8.000 |
| context_chars | 5718.397 | 4798.640 |
| mean_passage_chars | 571.840 | 599.830 |
| q_coverage | 0.919 | 0.765 |
| max_passage_coverage | 0.663 | 0.548 |
| mean_passage_coverage | 0.444 | 0.427 |
| tfidf_max | 0.425 | 0.299 |
| tfidf_mean | 0.238 | 0.204 |
| tfidf_concat | 0.276 | 0.226 |

##### p5 (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 0.759 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 0.716 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 0.737 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.872 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.871 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 0.900 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| **Jev P(sufficient)** | **0.945** [0.915, 0.972] | n=375 |
| Jev, within equal passage count | 0.928 | strata with both classes, n=256 |
| all surface + Jev (LR) | 0.952 | vs 0.900 surface alone |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 6.337 | 3.453 |
| context_chars | 3247.307 | 1842.347 |
| mean_passage_chars | 508.270 | 418.459 |
| q_coverage | 0.871 | 0.520 |
| max_passage_coverage | 0.652 | 0.406 |
| mean_passage_coverage | 0.475 | 0.357 |
| tfidf_max | 0.419 | 0.232 |
| tfidf_mean | 0.269 | 0.180 |
| tfidf_concat | 0.317 | 0.197 |

#### 2wiki
P5 context rebuilt from the log; passage count differs from the logged `n_passages` for 0 questions.

##### pool (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.878 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.890 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 10.000 | 7.493 |
| context_chars | 3747.317 | 2596.667 |
| mean_passage_chars | 374.732 | 340.866 |
| q_coverage | 0.864 | 0.608 |
| max_passage_coverage | 0.579 | 0.437 |
| mean_passage_coverage | 0.319 | 0.289 |
| tfidf_max | 0.440 | 0.259 |
| tfidf_mean | 0.172 | 0.140 |
| tfidf_concat | 0.268 | 0.180 |

##### p5 (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 0.839 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 0.835 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 0.844 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.920 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.916 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 0.940 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| **Jev P(sufficient)** | **0.960** [0.939, 0.978] | n=375 |
| Jev, within equal passage count | 0.887 | strata with both classes, n=279 |
| all surface + Jev (LR) | 0.979 | vs 0.940 surface alone |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 5.577 | 2.147 |
| context_chars | 2420.657 | 954.093 |
| mean_passage_chars | 473.695 | 267.396 |
| q_coverage | 0.783 | 0.361 |
| max_passage_coverage | 0.577 | 0.314 |
| mean_passage_coverage | 0.399 | 0.275 |
| tfidf_max | 0.440 | 0.186 |
| tfidf_mean | 0.240 | 0.144 |
| tfidf_concat | 0.310 | 0.154 |


## Faz 2 — 2Wiki by question type

Report: `results/faz2/twowiki_subtypes.md` · JSON: `results/faz2/twowiki_subtypes.json`
 · Fields: `generators.<size>.<P4|P4o>.<type>.{delta_em,delta_em_ci95,all_gold_kept}`

### 2Wiki: P0 → P4 by question type

P4 = Jev rerank (top-10) + Jev filter (bridge prompt, P(needed) ≥ 0.5); P4o = the same with Clef-Flash. Answerable questions only. ΔEM is pipeline minus P0 on the same questions, 95% bootstrap CI. `all gold kept` is the share whose filtered context still has every supporting passage. The last two columns are EM on the questions that lost a supporting passage, for the pipeline and for P0.

#### P4, G-small

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.329 | 0.271 | -0.057 [-0.143, +0.029] | 100.0% | 0 | — | — |
| compositional | 130 | 0.200 | 0.292 | +0.092 [+0.031, +0.162] | 92.3% | 10 | 0.100 | 0.000 |
| inference | 35 | 0.000 | 0.143 | +0.143 [+0.029, +0.257] | 85.7% | 5 | 0.000 | 0.000 |
| bridge_comparison | 65 | 0.723 | 0.769 | +0.046 [-0.062, +0.154] | 86.2% | 9 | 1.000 | 0.778 |
| all | 300 | 0.320 | 0.373 | +0.053 [+0.010, +0.097] | 92.0% | 24 | 0.417 | 0.292 |

#### P4, G-large

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.857 | 0.871 | +0.014 [-0.057, +0.086] | 100.0% | 0 | — | — |
| compositional | 130 | 0.408 | 0.338 | -0.069 [-0.123, -0.015] | 92.3% | 10 | 0.000 | 0.400 |
| inference | 35 | 0.400 | 0.371 | -0.029 [-0.200, +0.143] | 85.7% | 5 | 0.000 | 0.600 |
| bridge_comparison | 65 | 0.785 | 0.677 | -0.108 [-0.231, +0.015] | 86.2% | 9 | 0.333 | 1.000 |
| all | 300 | 0.593 | 0.540 | -0.053 [-0.097, -0.010] | 92.0% | 24 | 0.125 | 0.667 |

#### P4o, G-large

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.857 | 0.014 | -0.843 [-0.915, -0.757] | 0.0% | 70 | 0.014 | 0.857 |
| compositional | 130 | 0.408 | 0.054 | -0.354 [-0.438, -0.269] | 1.5% | 128 | 0.047 | 0.406 |
| inference | 35 | 0.400 | 0.114 | -0.286 [-0.457, -0.114] | 17.1% | 29 | 0.034 | 0.414 |
| bridge_comparison | 65 | 0.785 | 0.000 | -0.785 [-0.877, -0.677] | 0.0% | 65 | 0.000 | 0.785 |
| all | 300 | 0.593 | 0.040 | -0.553 [-0.607, -0.493] | 2.7% | 292 | 0.027 | 0.599 |


## Faz 2 — Option-name invariance (T3)

Report: `results/faz2/label_invariance.md` · JSON: `results/faz2/label_invariance.json`
 · Fields: `<role>.<model>.<variant>.{accuracy,auroc,flip_vs_noul,flip_vs_semantic}`

### Option-name invariance (Tang & Zheng checklist T3)

Same items as Block B (A2: 20 queries × 10 passages; A4: 150). Each noul question re-asked as a two-option Choice whose descriptions are the noul criteria: `semantic` names match the descriptions, `neutral` = A/B, `swapped` = the semantic names on the opposite descriptions, `reversed` = semantic names with the negative option first. Decision = P(option carrying the `true` description) ≥ 0.5. Flip = the yes/no decision differs from the reference.

#### a2_filter — typesafe/jev-1.14

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 200 | 0 | 0.890 | 0.884 | 0.0% | 11.5% | 0.000 |
| semantic | 200 | 0 | 0.805 | 0.890 | 11.5% | 0.0% | 0.080 |
| neutral | 200 | 0 | 0.835 | 0.892 | 9.5% | 3.0% | 0.060 |
| swapped | 200 | 0 | 0.880 | 0.891 | 6.0% | 7.5% | 0.042 |
| reversed | 200 | 0 | 0.795 | 0.892 | 13.5% | 2.0% | 0.102 |

#### a2_filter — cloudflare/clef-flash

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 200 | 0 | 0.830 | 0.769 | 0.0% | 3.5% | 0.000 |
| semantic | 200 | 0 | 0.815 | 0.767 | 3.5% | 0.0% | 0.040 |
| neutral | 200 | 0 | 0.830 | 0.759 | 5.0% | 4.5% | 0.046 |
| swapped | 200 | 0 | 0.765 | 0.781 | 20.5% | 20.0% | 0.148 |
| reversed | 200 | 0 | 0.810 | 0.783 | 5.0% | 3.5% | 0.041 |

#### a4_abstention — typesafe/jev-1.14

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 150 | 0 | 0.827 | 0.881 | 0.0% | 2.7% | 0.000 |
| semantic | 150 | 0 | 0.827 | 0.890 | 2.7% | 0.0% | 0.061 |
| neutral | 150 | 0 | 0.807 | 0.885 | 2.0% | 3.3% | 0.054 |
| swapped | 150 | 0 | 0.767 | 0.871 | 16.7% | 14.0% | 0.149 |
| reversed | 150 | 0 | 0.827 | 0.894 | 2.7% | 4.0% | 0.059 |

#### a4_abstention — cloudflare/clef-flash

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 150 | 0 | 0.773 | 0.896 | 0.0% | 2.0% | 0.000 |
| semantic | 150 | 0 | 0.767 | 0.891 | 2.0% | 0.0% | 0.043 |
| neutral | 150 | 0 | 0.787 | 0.894 | 1.3% | 2.0% | 0.039 |
| swapped | 150 | 0 | 0.740 | 0.865 | 10.0% | 8.0% | 0.163 |
| reversed | 150 | 0 | 0.767 | 0.896 | 4.7% | 4.0% | 0.049 |


## Faz 2 — Confidence checks (C1, C2)

Report: `results/faz2/confidence_checks.md` · JSON: `results/faz2/confidence_checks.json`
 · Fields: `c2.<role>.<model>.accuracy_top_*; c1.<role>.<model>.{logged,platt,isotonic}`

### Confidence checks on Block B (checklist C2 and C1)

Block B V1 decisions with the schema retry substituted. Models with argmax-only output are absent (no confidence ordering).

#### C2 — accuracy among the most confident decisions

| role | model | n | all | top 50% | top 20% | top 10% | confidence at top 10% |
|---|---|---:|---:|---:|---:|---:|---:|
| a2_filter | cloudflare/clef | 1000 | 0.721 | 0.778 | 0.860 | 0.900 | 0.946 |
| a2_filter | cloudflare/clef-flash | 1000 | 0.823 | 0.932 | 0.940 | 0.950 | 0.900 |
| a2_filter | meta-llama/llama-3.3-70b-instruct | 1000 | 0.841 | 0.972 | 0.990 | 0.990 | 1.000 |
| a2_filter | openai/gpt-oss-120b | 676 | 0.840 | 0.840 | 0.822 | 0.838 | 1.000 |
| a2_filter | qwen/qwen3-14b | 1000 | 0.804 | 0.922 | 0.970 | 0.970 | 1.000 |
| a2_filter | typesafe/jev-1.14 | 1000 | 0.876 | 0.964 | 0.990 | 0.990 | 0.980 |
| a3a | cloudflare/clef | 200 | 0.600 | 0.730 | 0.775 | 0.800 | 0.899 |
| a3a | cloudflare/clef-flash | 200 | 0.720 | 0.840 | 0.875 | 0.950 | 0.919 |
| a3a | meta-llama/llama-3.3-70b-instruct | 200 | 0.420 | 0.510 | 0.600 | 0.900 | 1.000 |
| a3a | qwen/qwen3-14b | 200 | 0.555 | 0.570 | 0.775 | 0.900 | 1.000 |
| a3a | typesafe/jev-1.14 | 200 | 0.635 | 0.720 | 0.725 | 0.750 | 0.910 |
| a3b | cloudflare/clef | 200 | 0.785 | 0.900 | 0.925 | 0.950 | 0.978 |
| a3b | cloudflare/clef-flash | 200 | 0.695 | 0.860 | 0.925 | 0.900 | 0.939 |
| a3b | typesafe/jev-1.14 | 200 | 0.795 | 0.950 | 1.000 | 1.000 | 1.000 |
| a4_abstention | cloudflare/clef | 150 | 0.813 | 0.920 | 0.933 | 0.867 | 0.983 |
| a4_abstention | cloudflare/clef-flash | 150 | 0.773 | 0.920 | 0.933 | 0.867 | 0.938 |
| a4_abstention | meta-llama/llama-3.3-70b-instruct | 150 | 0.807 | 0.907 | 0.933 | 0.933 | 1.000 |
| a4_abstention | qwen/qwen3-14b | 150 | 0.733 | 0.853 | 0.900 | 0.800 | 1.000 |
| a4_abstention | typesafe/jev-1.14 | 150 | 0.827 | 0.893 | 0.833 | 0.867 | 0.970 |
| a5_groundedness | meta-llama/llama-3.3-70b-instruct | 355 | 0.862 | 0.989 | 1.000 | 1.000 | 1.000 |
| a5_groundedness | qwen/qwen3-14b | 355 | 0.896 | 0.994 | 1.000 | 1.000 | 1.000 |
| a5_groundedness | typesafe/jev-1.14 | 355 | 0.749 | 0.921 | 0.930 | 0.972 | 0.970 |

#### C1 — recalibration (out-of-fold, 5 folds grouped by unit)

† hard 0/1 answers (argmax only): recalibration only maps the two values to class frequencies, so the recalibrated ECE is not comparable to a graded probability.

| role | model | n | pos rate | ECE logged | ECE Platt | ECE isotonic | Brier logged | Brier Platt | Brier isotonic |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| a2_filter | anthropic/claude-haiku-5.5 † | 1000 | 0.20 | 0.163 | 0.000 | 0.000 | 0.163 | 0.116 | 0.116 |
| a2_filter | anthropic/claude-opus-5.5 † | 1000 | 0.20 | 0.130 | 0.008 | 0.008 | 0.130 | 0.082 | 0.082 |
| a2_filter | anthropic/claude-sonnet-5.5 † | 1000 | 0.20 | 0.164 | 0.000 | 0.000 | 0.164 | 0.096 | 0.096 |
| a2_filter | cloudflare/clef | 1000 | 0.20 | 0.273 | 0.021 | 0.036 | 0.203 | 0.107 | 0.110 |
| a2_filter | cloudflare/clef-flash | 1000 | 0.20 | 0.061 | 0.038 | 0.043 | 0.132 | 0.131 | 0.133 |
| a2_filter | meta-llama/llama-3.3-70b-instruct | 1000 | 0.20 | 0.143 | 0.037 | 0.041 | 0.148 | 0.118 | 0.118 |
| a2_filter | openai/gpt-5.4-nano † | 1000 | 0.20 | 0.200 | 0.013 | 0.013 | 0.200 | 0.143 | 0.143 |
| a2_filter | openai/gpt-oss-120b † | 1000 | 0.20 | 0.159 | 0.031 | 0.031 | 0.159 | 0.132 | 0.132 |
| a2_filter | qwen/qwen3-14b | 1000 | 0.20 | 0.187 | 0.029 | 0.012 | 0.186 | 0.125 | 0.122 |
| a2_filter | qwen/qwen3-30b-a3b-instruct-2507 † | 1000 | 0.20 | 0.244 | 0.000 | 0.000 | 0.244 | 0.140 | 0.140 |
| a2_filter | typesafe/jev-1.14 | 1000 | 0.20 | 0.081 | 0.047 | 0.038 | 0.099 | 0.094 | 0.091 |
| a3a | anthropic/claude-haiku-5.5 † | 200 | 0.83 | 0.390 | 0.040 | 0.040 | 0.390 | 0.128 | 0.128 |
| a3a | anthropic/claude-opus-5.5 † | 200 | 0.83 | 0.345 | 0.049 | 0.036 | 0.345 | 0.126 | 0.126 |
| a3a | anthropic/claude-sonnet-5.5 † | 200 | 0.83 | 0.500 | 0.050 | 0.050 | 0.500 | 0.133 | 0.133 |
| a3a | cloudflare/clef | 200 | 0.83 | 0.264 | 0.057 | 0.072 | 0.233 | 0.137 | 0.149 |
| a3a | cloudflare/clef-flash | 200 | 0.83 | 0.144 | 0.039 | 0.077 | 0.186 | 0.140 | 0.141 |
| a3a | meta-llama/llama-3.3-70b-instruct | 200 | 0.83 | 0.562 | 0.069 | 0.079 | 0.546 | 0.134 | 0.134 |
| a3a | openai/gpt-5.4-nano † | 200 | 0.83 | 0.470 | 0.070 | 0.070 | 0.470 | 0.136 | 0.136 |
| a3a | openai/gpt-oss-120b † | 200 | 0.83 | 0.325 | 0.062 | 0.062 | 0.325 | 0.132 | 0.132 |
| a3a | qwen/qwen3-14b | 200 | 0.83 | 0.427 | 0.059 | 0.075 | 0.419 | 0.140 | 0.138 |
| a3a | qwen/qwen3-30b-a3b-instruct-2507 † | 200 | 0.83 | 0.360 | 0.054 | 0.054 | 0.360 | 0.139 | 0.139 |
| a3a | typesafe/jev-1.14 | 200 | 0.83 | 0.271 | 0.050 | 0.101 | 0.242 | 0.138 | 0.139 |
| a4_abstention | anthropic/claude-haiku-5.5 † | 150 | 0.47 | 0.287 | 0.085 | 0.086 | 0.287 | 0.203 | 0.203 |
| a4_abstention | anthropic/claude-opus-5.5 † | 150 | 0.47 | 0.100 | 0.001 | 0.002 | 0.100 | 0.087 | 0.087 |
| a4_abstention | anthropic/claude-sonnet-5.5 † | 150 | 0.47 | 0.147 | 0.001 | 0.001 | 0.147 | 0.119 | 0.119 |
| a4_abstention | cloudflare/clef | 150 | 0.47 | 0.123 | 0.085 | 0.097 | 0.132 | 0.110 | 0.117 |
| a4_abstention | cloudflare/clef-flash | 150 | 0.47 | 0.153 | 0.112 | 0.105 | 0.150 | 0.130 | 0.135 |
| a4_abstention | meta-llama/llama-3.3-70b-instruct | 150 | 0.47 | 0.183 | 0.075 | 0.065 | 0.177 | 0.141 | 0.146 |
| a4_abstention | openai/gpt-5.4-nano † | 150 | 0.47 | 0.320 | 0.086 | 0.071 | 0.320 | 0.222 | 0.222 |
| a4_abstention | openai/gpt-oss-120b † | 150 | 0.47 | 0.187 | 0.025 | 0.026 | 0.187 | 0.150 | 0.150 |
| a4_abstention | qwen/qwen3-14b | 150 | 0.47 | 0.256 | 0.068 | 0.082 | 0.248 | 0.177 | 0.176 |
| a4_abstention | qwen/qwen3-30b-a3b-instruct-2507 † | 150 | 0.47 | 0.287 | 0.017 | 0.017 | 0.287 | 0.193 | 0.193 |
| a4_abstention | typesafe/jev-1.14 | 150 | 0.47 | 0.131 | 0.083 | 0.109 | 0.147 | 0.139 | 0.147 |
| a5_groundedness | anthropic/claude-haiku-5.5 † | 355 | 0.92 | 0.268 | 0.001 | 0.001 | 0.268 | 0.067 | 0.067 |
| a5_groundedness | anthropic/claude-opus-5.5 † | 354 | 0.92 | 0.178 | 0.029 | 0.029 | 0.178 | 0.061 | 0.061 |
| a5_groundedness | anthropic/claude-sonnet-5.5 † | 354 | 0.92 | 0.212 | 0.014 | 0.014 | 0.212 | 0.063 | 0.063 |
| a5_groundedness | meta-llama/llama-3.3-70b-instruct | 355 | 0.92 | 0.130 | 0.020 | 0.017 | 0.127 | 0.057 | 0.054 |
| a5_groundedness | openai/gpt-5.4-nano † | 355 | 0.92 | 0.217 | 0.008 | 0.008 | 0.217 | 0.064 | 0.064 |
| a5_groundedness | openai/gpt-oss-120b † | 355 | 0.92 | 0.115 | 0.006 | 0.006 | 0.115 | 0.053 | 0.053 |
| a5_groundedness | qwen/qwen3-14b | 355 | 0.92 | 0.107 | 0.023 | 0.022 | 0.103 | 0.058 | 0.051 |
| a5_groundedness | qwen/qwen3-30b-a3b-instruct-2507 † | 355 | 0.92 | 0.065 | 0.007 | 0.007 | 0.065 | 0.056 | 0.056 |
| a5_groundedness | typesafe/jev-1.14 | 355 | 0.92 | 0.205 | 0.022 | 0.043 | 0.169 | 0.075 | 0.078 |

## Faz 2 — Tang & Zheng checklist mapping

Report: `results/faz2/tang_checklist.md`
 · Fields: `—`

### Tang & Zheng (2026) kontrol listesi — Jev-RAG eşlemesi

Kaynak: Lijuan Tang, Yuemeng Zheng, *Typed Decision Models: An Early Evidence Audit and
Evaluation Checklist*, arXiv:2609.32160 (Eylül 2026). 14 madde; makale sayısal eşik vermiyor,
yöntemsel öneri veriyor. "Denetim" sütunu makalenin 28 çalışmalık taramasında maddeyi karşılayan
oran (uygulanabilir olanlar içinde; boş = makale puanlamamış).

Durum: ✅ karşılanıyor · 🟡 kısmen · ❌ eksik. Tarih: 27 Kasım 2026.

| # | Madde (özet) | Denetim | Jev-RAG durumu | Kanıt | Eksik / makalede yazılacak |
|---|---|---|---|---|---|
| B1 | Sıradan bir LM'den etiket log-olasılığı baseline'ı (tercihen aynı omurga) | 5/26 | 🟡 | Blok B'de açık modellerde M1 (token logprob): Qwen3-14B, Llama-3.3-70B, gpt-oss-120b (Cerebras'ta A1/A2'de %63–68 kapsama). Clef aynı Decisions API ile açık karar modeli. `results/blockB/report.md` (ECE/Brier sütunları) | Jev'in omurgası bilinmiyor, aynı-omurga baseline'ı mümkün değil — sınırlılık. Qwen30B (Nebius) logprob döndürmüyor; M1 kapsaması rol ve model başına raporlanmalı. |
| B2 | Eşik kararı başka modele devrediyorsa ucuz üretken cascade baseline'ı | 1/5 | 🟡 | P9 (her karar yuvasında Haiku), P6 (Jev route → G-büyük). `results/blockC/report*.md` | P6'nın karşısına "her zaman küçük, `unknown` derse büyük" gibi bir LLM-cascade baseline'ı yok. Ya eklenmeli ya sınırlılık. |
| B3 | Etiketli veri varsa görev-özel model (encoder, sınıflandırıcı, probe) | 7/13 | 🟡 | Rerank: cross-encoder (P2). A5: LettuceDetect + HHEM (`results/faz1/a5_baselines.md`) — LettuceDetect claim F1 0,638 vs Jev 0,239. | A2 filtre ve A4 abstention için görev-özel model yok (ör. HotpotQA supporting-fact sınıflandırıcısı). LettuceDetect'in RAGTruth'ta eğitildiği (alan içi) belirtilmeli. |
| T1 | Modeller arası yayılımı raporla; doymuş testte eşitlik iddiası kurma | — | 🟡 | Blok B her rolde 10 modeli birlikte gösteriyor. | A1'de tüm modeller 0,87–0,95 (tavana yakın): A1'deki "eşdeğer" sonuçları doymuş test uyarısıyla verilmeli. |
| T2 | Tekrar / sıra / ifade değişikliğinde karar bazında tutarlılık | 17/26 | 🟡 | Blok D: 10 tekrar, karar değişimi %0, P std 0,003. Blok E (n=12): paraphrase ve seçenek sırası değişimi %0. Faz 0: Clef sıra testi Spearman 0,99. A3b iki seçenek sırasıyla. | Blok B'nin "Consistency and wording" tabloları boş (V1 dışında tekrar/paraphrase koşulmadı). Kanıt Jev tarafında küçük n'li; LLM'ler için yok. |
| T3 | Seçenek adı değişmezlik testi (adları takas et; nötr vs anlamlı adlar) | 1/27 | ✅ (27 Kasım) | `results/faz2/label_invariance.md`: A2 (200) ve A4 (150), Jev + Clef-Flash, 4 varyant (anlamlı, nötr A/B, ters adlar, ters sıra). Ters adlarda karar değişimi Jev A2 %6, Jev A4 %16,7, Clef A2 %20,5, Clef A4 %10. AUROC tüm varyantlarda ±0,03 içinde. | Adlar tanımların önüne geçebiliyor (özellikle Jev A4, Clef A2); sıralama korunuyor, 0,5'teki karar kayıyor. Ayrıca noul→Choice biçim değişikliği tek başına Jev A2'de %10–13 karar değiştiriyor. Sınırlılık olarak yazılmalı. |
| T4 | Veri kökeni: sentetik mi gerçek mi, gold kaynağı, benchmark modelden eski mi | — | 🟡 | Tüm veri setleri kamuya açık ve Jev'den eski (HotpotQA, 2Wiki, SciFact, SQuAD 2.0, NQ, RAGTruth). Cevapsız sorular sentetik (gold çıkarma). Sızıntı kontrolü (`results/leakage/report.md`): pasaj sayısı tek başına AUROC 1,0. | Kontaminasyon olasılığı ve gold-çıkarma yapısının yüzey ipucu taşıdığı Yöntem/Sınırlılık'ta açıkça yazılmalı. |
| R1 | Kesin model sürümü ve koşu tarihi | — | ✅ | Her satırda `model_returned` (jev-1.14-20261014); sağlayıcı/quantization `configs/model_capabilities.json`, değişiklikler `configs/provider_history.json`; run id'lerinde tarih. Clef için sağlayıcı + doğrulama tarihi. | gpt-oss sağlayıcısının role göre farklı olduğu (A1/A2 Cerebras, diğerleri DekaLLM) yazılmalı. |
| R2 | Manşet sonuçlarda GA/anlamlılık; mümkünse tekrar-koşu kararlılığı | 15/27 | ✅ | Birim bazında bootstrap GA'lar, eşdeğerlik (TOST), MDD, 58 karşılaştırmada Holm (`results/blockB/comparisons.json`). Blok C eşleştirilmiş bootstrap. | Tekrar-koşu kararlılığı yalnız Blok D (Jev). |
| R3 | Test verisini gördükten sonra seçilen prompt/eşik/baseline'ları açıkla | — | 🟡 | Blok C eşikleri dev setlerinde seçildi; 1.3 eşiği önceden kaydedilmiş kuralla (`results/faz1/abstain_preregistration.md`). | Açıklanması gerekenler: orijinal 100 soruluk Blok C setine karşı v2 ayarları yapıldı (`queries.py` notu); P4-open'da Jev eşiğinin kullanılması tasarım kararı; A5'te LettuceDetect "span" eşlemesinin manşet seçilmesi (üç varyant raporlandı); Opus/Haiku retry'ı sonuçlardan sonra eklendi. |
| C1 | Olasılık kullanılıyorsa kalibrasyon (ECE, Brier, reliability); held-out; yeniden kalibrasyon öncesi/sonrası | 13/17 | ✅ (28 Kasım) | Blok B ECE/Brier; Excel "Kalibrasyon" sayfası. `results/faz2/confidence_checks.md`: 5 katlı, birim gruplu, katman dışı Platt ve isotonic. Jev ECE: A2 0,081→0,047, A3a 0,271→0,050, A4 0,131→0,083, A5 0,205→0,022 (Platt). | Sert 0/1 çıktı veren modellerde (argmax) yeniden kalibrasyon yalnız iki değeri sınıf frekanslarına eşliyor; bu satırlar † ile işaretli ve karşılaştırılmamalı. Clef'in P4-open çöküşü bu madde altında tartışılmalı. |
| C2 | En yüksek güvenli örneklerde doğruluk, görev bazında | — | ✅ (28 Kasım) | `results/faz2/confidence_checks.md`: rol ve model başına tüm/üst %50/%20/%10 doğruluk. Jev üst %10: A2 0,99, A3a 0,75, A3b 1,00, A4 0,87, A5 0,97. 1.3'te coverage–risk ve E-AURC. | Olasılığı olmayan (argmax) modeller sıralanamadığı için tabloda yok. |
| C3 | Eşikler değerlendirme setinden ayrı veride seçilmeli / önceden sabitlenmeli; transfer testi | 7/7 | 🟡 | Dev kalibrasyonu + önceden kaydedilmiş 1.3 kuralı. | Donmuş eşiğin başka iş yüküne/modele transferi test edilmedi — tek örnek P4-open (Jev eşiği Clef'te çöküyor), bu bir transfer başarısızlığı olarak raporlanabilir. |
| C4 | Latency iddiası varsa önbellekli ve önbelleksiz; servis yeri, eşzamanlılık, doğru sonuç başına maliyet | 3/20 | ✅ | Blok C'den latency kaldırıldı (önbellek bozuyordu). Latency iddiası Blok B önbelleksiz çağrılar + Blok D (eşzamanlılık taraması, soak, burst). Blok C'de $/doğru cevap. Excel "Latency & Maliyet": yalnız önbelleksiz çağrılar. | Servis yeri (OpenRouter → TypeSafe, istemci tarafı ölçüm) metinde belirtilmeli. |

#### Özet

- Karşılanan: R1, R2, T3 (27 Kasım ek koşusu), C1 ve C2 (28 Kasım, API'siz), C4.
- Kısmen: B1, B2, B3, T1, T2, T4, R3, C3 — çoğu yazımla kapanır.
- Eksik: yok. T3 27 Kasım'da koşuldu (0,07 $); sonuç karışık — bkz. tablo.

#### Önerilen ek işler (öncelik sırasıyla)

1. ~~T3 deneyi~~ — yapıldı.
2. ~~C2 tablosu~~ — yapıldı. (API'siz): Blok B'deki her rol ve model için en güvenli %10/%20/%50'de doğruluk.
3. ~~C1 yeniden kalibrasyon~~ — yapıldı. (API'siz): Blok A dev loglarında Platt/isotonic, Blok B testinde öncesi/sonrası ECE.
4. **T2 genişletmesi** (ücretli): Blok B'de 50 öğede 5 tekrar + paraphrase, Jev ve 2–3 LLM.
5. Geri kalanlar Yöntem/Sınırlılık metnine yazılacak notlar.

## Block C matrix, original set

Report: `results/blockC/report.md`
 · Fields: `runs/c_* traces (P3-open/P4-open included)`

### Block C — RAG cost

Questions are HotpotQA distractor items: a pool of 10 passages stands in for top-50 retrieved then cut to top-10. NQ is not included, because it needs a Wikipedia index. Chunk counts of 20 or 50, chunk length, and the API versus self-hosted crossover are not measured. Local cross-encoder time is priced from the measured wall time in the cost breakdown, separately from API spend.

Reranked context is top-8 against top-10 for P0. Rerank score: relevance. Filter (standard prompt) keeps P(true) ≥ 0.3, abstention hands off below P(sufficient) 0.4, and P6 sends a question to G-large when P(large) ≥ 0.15 on the `multi_hop` question. These values come from `calibration.md` (A2 dev split).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $2.81.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

#### large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $4.43 | $4.53 | $0.0086 | 0.660 | 0.811 | — | 0.0% | 0.0% | 0.0% | 1412 |
| P1 | $4.33 | $4.43 | $0.0087 | 0.640 | 0.807 | — | 0.0% | 0.0% | 15.1% | 1147 |
| P2 | $3.74 | $3.84 | $0.0071 | 0.680 | 0.811 | — | 0.0% | 0.0% | 0.0% | 1176 |
| P3 | $3.79 | $3.89 | $0.0073 | 0.670 | 0.802 | — | 0.0% | 0.0% | 3.6% | 1149 |
| P3-open | $3.86 | $3.96 | $0.0083 | 0.600 | 0.737 | — | 0.0% | 0.0% | 3.2% | 1172 |
| P4 | $1.63 | $1.73 | $0.0034 | 0.640 | 0.755 | — | 0.0% | 0.0% | 18.2% | 334 |
| P4-open | $1.22 | $1.32 | $0.0050 | 0.330 | 0.406 | — | 0.0% | 0.0% | 17.6% | 199 |
| P5 | $1.36 | $545.46 | $1.10 | 0.620 | 0.718 | — | 12.0% | 88.0% | 23.6% | 334 |
| P7 | $1.43 | $545.53 | $1.10 | 0.620 | 0.718 | 40.7% | 12.0% | 88.0% | 22.5% | 334 |
| P8 | $1.39 | $545.49 | $1.10 | 0.620 | 0.718 | 87.9% | 12.0% | 88.0% | 23.2% | 334 |
| P9 | $1.63 | $1361.73 | $6.81 | 0.250 | 0.307 | — | 61.0% | 96.0% | 73.2% | 208 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 100 | -0.020 | (-0.080, +0.040) |
| P2 | 100 | +0.020 | (-0.030, +0.070) |
| P3 | 100 | +0.010 | (-0.030, +0.060) |
| P3-open | 100 | -0.060 | (-0.140, +0.020) |
| P4 | 100 | -0.020 | (-0.090, +0.050) |
| P4-open | 100 | -0.330 | (-0.430, -0.230) |
| P5 | 100 | -0.040 | (-0.110, +0.040) |
| P7 | 100 | -0.040 | (-0.110, +0.040) |
| P8 | 100 | -0.040 | (-0.110, +0.040) |
| P9 | 100 | -0.410 | (-0.510, -0.310) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $4.43 | 0 | $0.0000 | $0.1000 | $4.53 | $0.0000 | $4.53 |
| P1 | $4.33 | 0 | $0.0000 | $0.1000 | $4.43 | $0.0000 | $4.43 |
| P2 | $3.74 | 724 | $0.2023 | $0.1000 | $4.04 | $0.0000 | $4.04 |
| P3 | $3.79 | 0 | $0.0000 | $0.1000 | $3.89 | $0.0000 | $3.89 |
| P3-open | $3.86 | 0 | $0.0000 | $0.1000 | $3.96 | $0.0000 | $3.96 |
| P4 | $1.63 | 0 | $0.0000 | $0.1000 | $1.73 | $0.0000 | $1.73 |
| P4-open | $1.22 | 0 | $0.0000 | $0.1000 | $1.32 | $0.0000 | $1.32 |
| P5 | $1.36 | 0 | $0.0000 | $0.1000 | $1.46 | $544.00 | $545.46 |
| P7 | $1.43 | 0 | $0.0000 | $0.1000 | $1.53 | $544.00 | $545.53 |
| P8 | $1.39 | 0 | $0.0000 | $0.1000 | $1.49 | $544.00 | $545.49 |
| P9 | $1.63 | 0 | $0.0000 | $0.1000 | $1.73 | $1360.00 | $1361.73 |

P2 compute $/1k at each rate: laptop_amortised $0.0201, cloud_cpu_c7i_2xlarge $0.0718, cloud_gpu_g5_xlarge $0.2023.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 18.7% | 0.0% | 0.0% | — | — | 15.1% |
| P2 | 16.7% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 18.6% | 0.0% | 0.0% | — | — | 3.6% |
| P3-open | 17.0% | 0.0% | 0.0% | — | — | 3.2% |
| P4 | 76.4% | 0.0% | 0.0% | — | — | 18.2% |
| P4-open | 85.9% | 0.0% | 0.0% | — | — | 17.6% |
| P5 | 76.4% | 27.2% | 88.0% | — | — | 23.6% |
| P7 | 76.4% | 27.2% | 88.0% | — | — | 22.5% |
| P8 | 76.4% | 27.2% | 88.0% | — | — | 23.2% |
| P9 | 85.2% | 68.0% | 96.0% | — | — | 73.2% |

P1 EM is 0.640 at $4.43 per 1k queries. The cheapest pipeline within 2 EM points is P4, saving 61.0% against P1.

P5 (Jev decisions) EM 0.620 at $545.46/1k; P9 (same stages, cheap LLM) EM 0.250 at $1361.73/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1412 context tokens, EM 0.660, $4.53/1k. P3 keeps 1149 tokens, EM 0.670, $3.89/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.53 | $4.43 | $3.89 | $545.46 | $545.49 | $1361.73 |
| Jev price ×2 | $4.53 | $4.43 | $4.03 | $545.81 | $545.85 | $1361.73 |
| Jev price ×5 | $4.53 | $4.43 | $4.45 | $546.84 | $546.96 | $1361.73 |
| Jev price ×10 | $4.53 | $4.43 | $5.15 | $548.57 | $548.80 | $1361.73 |
| human handoff $0.5000 | $4.53 | $4.43 | $3.89 | $137.46 | $137.49 | $341.73 |
| human handoff $2.00 | $4.53 | $4.43 | $3.89 | $545.46 | $545.49 | $1361.73 |
| human handoff $5.00 | $4.53 | $4.43 | $3.89 | $1361.46 | $1361.49 | $3401.73 |

#### routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.33 | $545.43 | $1.10 | 0.620 | 0.712 | — | 12.0% | 88.0% | 24.9% | 334 |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.33 | 0 | $0.0000 | $0.1000 | $1.43 | $544.00 | $545.43 |

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 27.2% | 88.0% | 6.6% | 0.000 | 24.9% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

##### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


#### small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1467 | $0.2467 | $0.0006 | 0.510 | 0.673 | — | 0.0% | 0.0% | 0.0% | 1412 |
| P1 | $0.7882 | $0.8882 | $0.0021 | 0.540 | 0.691 | — | 0.0% | 0.0% | 75.2% | 1147 |
| P2 | $0.1233 | $0.2233 | $0.0006 | 0.500 | 0.660 | — | 0.0% | 0.0% | 0.0% | 1176 |
| P3 | $0.2610 | $0.3610 | $0.0009 | 0.500 | 0.647 | — | 0.0% | 0.0% | 38.8% | 1149 |
| P4 | $0.3560 | $0.4560 | $0.0010 | 0.570 | 0.711 | — | 0.0% | 0.0% | 69.0% | 334 |
| P5 | $0.3779 | $544.48 | $1.26 | 0.540 | 0.663 | — | 12.0% | 88.0% | 72.2% | 334 |
| P7 | $0.4478 | $544.55 | $1.26 | 0.540 | 0.663 | 46.2% | 12.0% | 88.0% | 62.9% | 334 |
| P8 | $0.4007 | $544.50 | $1.26 | 0.540 | 0.663 | 86.8% | 12.0% | 88.0% | 68.9% | 334 |
| P9 | $1.28 | $1361.38 | $8.51 | 0.200 | 0.270 | — | 61.0% | 96.0% | 91.9% | 208 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 100 | +0.030 | (-0.050, +0.110) |
| P2 | 100 | -0.010 | (-0.070, +0.050) |
| P3 | 100 | -0.010 | (-0.100, +0.080) |
| P4 | 100 | +0.060 | (-0.030, +0.150) |
| P5 | 100 | +0.030 | (-0.060, +0.120) |
| P7 | 100 | +0.030 | (-0.060, +0.120) |
| P8 | 100 | +0.030 | (-0.060, +0.120) |
| P9 | 100 | -0.310 | (-0.400, -0.220) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1467 | 0 | $0.0000 | $0.1000 | $0.2467 | $0.0000 | $0.2467 |
| P1 | $0.7882 | 0 | $0.0000 | $0.1000 | $0.8882 | $0.0000 | $0.8882 |
| P2 | $0.1233 | 724 | $0.2023 | $0.1000 | $0.4256 | $0.0000 | $0.4256 |
| P3 | $0.2610 | 0 | $0.0000 | $0.1000 | $0.3610 | $0.0000 | $0.3610 |
| P4 | $0.3560 | 0 | $0.0000 | $0.1000 | $0.4560 | $0.0000 | $0.4560 |
| P5 | $0.3779 | 0 | $0.0000 | $0.1000 | $0.4779 | $544.00 | $544.48 |
| P7 | $0.4478 | 0 | $0.0000 | $0.1000 | $0.5478 | $544.00 | $544.55 |
| P8 | $0.4007 | 0 | $0.0000 | $0.1000 | $0.5007 | $544.00 | $544.50 |
| P9 | $1.28 | 0 | $0.0000 | $0.1000 | $1.38 | $1360.00 | $1361.38 |

P2 compute $/1k at each rate: laptop_amortised $0.0201, cloud_cpu_c7i_2xlarge $0.0718, cloud_gpu_g5_xlarge $0.2023.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 18.7% | 0.0% | 0.0% | — | — | 75.2% |
| P2 | 16.7% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 18.6% | 0.0% | 0.0% | — | — | 38.8% |
| P4 | 76.4% | 0.0% | 0.0% | — | — | 69.0% |
| P5 | 76.4% | 27.2% | 88.0% | — | — | 72.2% |
| P7 | 76.4% | 27.2% | 88.0% | — | — | 62.9% |
| P8 | 76.4% | 27.2% | 88.0% | — | — | 68.9% |
| P9 | 85.2% | 68.0% | 96.0% | — | — | 91.9% |

P1 EM is 0.540 at $0.8882 per 1k queries. No other pipeline is within 2 EM points of it.

P5 (Jev decisions) EM 0.540 at $544.48/1k; P9 (same stages, cheap LLM) EM 0.200 at $1361.38/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1412 context tokens, EM 0.510, $0.2467/1k. P3 keeps 1149 tokens, EM 0.500, $0.3610/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2467 | $0.8882 | $0.3610 | $544.48 | $544.50 | $1361.38 |
| Jev price ×2 | $0.2467 | $0.8882 | $0.5010 | $544.82 | $544.87 | $1361.38 |
| Jev price ×5 | $0.2467 | $0.8882 | $0.9209 | $545.86 | $545.97 | $1361.38 |
| Jev price ×10 | $0.2467 | $0.8882 | $1.62 | $547.58 | $547.81 | $1361.38 |
| human handoff $0.5000 | $0.2467 | $0.8882 | $0.3610 | $136.48 | $136.50 | $341.38 |
| human handoff $2.00 | $0.2467 | $0.8882 | $0.3610 | $544.48 | $544.50 | $1361.38 |
| human handoff $5.00 | $0.2467 | $0.8882 | $0.3610 | $1360.48 | $1360.50 | $3401.38 |


## Block C matrix, HotpotQA expansion

Report: `results/blockC/report_hotpotqa.md`
 · Fields: `runs/cx_hotpotqa_* traces`

### Block C — RAG cost, hotpotqa expansion

Independent HotpotQA distractor test set: questions drawn from the A2 test split with the 100 questions of the original run removed, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter (bridge prompt) keeps P(true) ≥ 0.5, abstention hands off below P(sufficient) 0.65, and P6 sends a question to G-large when P(large) ≥ 0.05 on the `multi_hop` question. These values come from `calibration_hotpotqa.md` (hotpotqa dev split only).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $10.11.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

#### large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.807 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P1 | $5.05 | $5.15 | $0.0100 | 0.647 | 0.801 | — | 0.0% | 0.0% | 12.9% | 1383 |
| P2 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.802 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P3 | $4.53 | $4.63 | $0.0091 | 0.633 | 0.796 | — | 0.0% | 0.0% | 3.0% | 1383 |
| P3-open | $4.52 | $4.62 | $0.0091 | 0.633 | 0.785 | — | 0.0% | 0.0% | 2.8% | 1383 |
| P4 | $2.93 | $3.03 | $0.0059 | 0.643 | 0.796 | — | 0.0% | 0.0% | 13.3% | 741 |
| P4-open | $1.02 | $1.12 | $0.0041 | 0.343 | 0.437 | — | 0.0% | 0.0% | 26.0% | 127 |
| P5 | $2.31 | $621.08 | $1.40 | 0.553 | 0.693 | — | 16.0% | 90.7% | 18.8% | 741 |
| P7 | $2.43 | $621.20 | $1.40 | 0.553 | 0.693 | 42.1% | 16.0% | 90.7% | 17.9% | 741 |
| P8 | $2.35 | $621.11 | $1.40 | 0.553 | 0.693 | 90.3% | 16.0% | 90.7% | 18.5% | 741 |
| P9 | $2.26 | $1133.03 | $3.93 | 0.360 | 0.434 | — | 47.3% | 93.3% | 67.3% | 375 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.010 | (-0.033, +0.010) |
| P2 | 300 | +0.000 | (-0.023, +0.023) |
| P3 | 300 | -0.023 | (-0.047, +0.000) |
| P3-open | 300 | -0.023 | (-0.050, +0.000) |
| P4 | 300 | -0.013 | (-0.040, +0.010) |
| P4-open | 300 | -0.313 | (-0.367, -0.260) |
| P5 | 300 | -0.103 | (-0.140, -0.063) |
| P7 | 300 | -0.103 | (-0.140, -0.063) |
| P8 | 300 | -0.103 | (-0.140, -0.063) |
| P9 | 300 | -0.297 | (-0.347, -0.243) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $4.39 | 0 | $0.0000 | $0.1000 | $4.49 | $0.0000 | $4.49 |
| P1 | $5.05 | 0 | $0.0000 | $0.1000 | $5.15 | $0.0000 | $5.15 |
| P2 | $4.39 | 619 | $0.1730 | $0.1000 | $4.66 | $0.0000 | $4.66 |
| P3 | $4.53 | 0 | $0.0000 | $0.1000 | $4.63 | $0.0000 | $4.63 |
| P3-open | $4.52 | 0 | $0.0000 | $0.1000 | $4.62 | $0.0000 | $4.62 |
| P4 | $2.93 | 0 | $0.0000 | $0.1000 | $3.03 | $0.0000 | $3.03 |
| P4-open | $1.02 | 0 | $0.0000 | $0.1000 | $1.12 | $0.0000 | $1.12 |
| P5 | $2.31 | 0 | $0.0000 | $0.1000 | $2.41 | $618.67 | $621.08 |
| P7 | $2.43 | 0 | $0.0000 | $0.1000 | $2.53 | $618.67 | $621.20 |
| P8 | $2.35 | 0 | $0.0000 | $0.1000 | $2.45 | $618.67 | $621.11 |
| P9 | $2.26 | 0 | $0.0000 | $0.1000 | $2.36 | $1130.67 | $1133.03 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 12.9% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.0% |
| P3-open | 0.0% | 0.0% | 0.0% | — | — | 2.8% |
| P4 | 46.4% | 0.0% | 0.0% | — | — | 13.3% |
| P4-open | 90.8% | 0.0% | 0.0% | — | — | 26.0% |
| P5 | 46.4% | 30.9% | 90.7% | — | — | 18.8% |
| P7 | 46.4% | 30.9% | 90.7% | — | — | 17.9% |
| P8 | 46.4% | 30.9% | 90.7% | — | — | 18.5% |
| P9 | 72.9% | 56.5% | 93.3% | — | — | 67.3% |

P1 EM is 0.647 at $5.15 per 1k queries. The cheapest pipeline within 2 EM points is P4, saving 41.2% against P1.

P5 (Jev decisions) EM 0.553 at $621.08/1k; P9 (same stages, cheap LLM) EM 0.360 at $1133.03/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.657, $4.49/1k. P3 keeps 1383 tokens, EM 0.633, $4.63/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.49 | $5.15 | $4.63 | $621.08 | $621.11 | $1133.03 |
| Jev price ×2 | $4.49 | $5.15 | $4.77 | $621.53 | $621.60 | $1133.03 |
| Jev price ×5 | $4.49 | $5.15 | $5.19 | $622.89 | $623.07 | $1133.03 |
| Jev price ×10 | $4.49 | $5.15 | $5.89 | $625.16 | $625.52 | $1133.03 |
| human handoff $0.5000 | $4.49 | $5.15 | $4.63 | $157.08 | $157.11 | $285.03 |
| human handoff $2.00 | $4.49 | $5.15 | $4.63 | $621.08 | $621.11 | $1133.03 |
| human handoff $5.00 | $4.49 | $5.15 | $4.63 | $1549.08 | $1549.11 | $2829.03 |

#### routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $2.20 | $620.97 | $1.39 | 0.557 | 0.697 | — | 16.0% | 90.7% | 20.1% | 741 |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $2.20 | 0 | $0.0000 | $0.1000 | $2.30 | $618.67 | $620.97 |

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 30.9% | 90.7% | 6.9% | -0.003 | 20.1% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

##### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


#### small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1464 | $0.2464 | $0.0006 | 0.513 | 0.677 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P1 | $0.8133 | $0.9133 | $0.0023 | 0.497 | 0.669 | — | 0.0% | 0.0% | 73.0% | 1383 |
| P2 | $0.1465 | $0.2465 | $0.0006 | 0.513 | 0.686 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P3 | $0.2865 | $0.3865 | $0.0010 | 0.503 | 0.677 | — | 0.0% | 0.0% | 36.2% | 1383 |
| P4 | $0.4871 | $0.5871 | $0.0014 | 0.540 | 0.717 | — | 0.0% | 0.0% | 68.8% | 741 |
| P5 | $0.5153 | $619.28 | $1.66 | 0.467 | 0.626 | — | 16.0% | 90.7% | 73.7% | 741 |
| P7 | $0.6348 | $619.40 | $1.66 | 0.467 | 0.626 | 42.5% | 16.0% | 90.7% | 61.7% | 741 |
| P8 | $0.5515 | $619.32 | $1.66 | 0.467 | 0.626 | 88.8% | 16.0% | 90.7% | 69.6% | 741 |
| P9 | $1.61 | $1132.38 | $4.52 | 0.313 | 0.399 | — | 47.3% | 93.3% | 92.9% | 375 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.017 | (-0.047, +0.017) |
| P2 | 300 | +0.000 | (-0.033, +0.033) |
| P3 | 300 | -0.010 | (-0.040, +0.023) |
| P4 | 300 | +0.027 | (-0.010, +0.063) |
| P5 | 300 | -0.047 | (-0.090, -0.003) |
| P7 | 300 | -0.047 | (-0.090, -0.003) |
| P8 | 300 | -0.047 | (-0.090, -0.003) |
| P9 | 300 | -0.200 | (-0.253, -0.140) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1464 | 0 | $0.0000 | $0.1000 | $0.2464 | $0.0000 | $0.2464 |
| P1 | $0.8133 | 0 | $0.0000 | $0.1000 | $0.9133 | $0.0000 | $0.9133 |
| P2 | $0.1465 | 619 | $0.1730 | $0.1000 | $0.4194 | $0.0000 | $0.4194 |
| P3 | $0.2865 | 0 | $0.0000 | $0.1000 | $0.3865 | $0.0000 | $0.3865 |
| P4 | $0.4871 | 0 | $0.0000 | $0.1000 | $0.5871 | $0.0000 | $0.5871 |
| P5 | $0.5153 | 0 | $0.0000 | $0.1000 | $0.6153 | $618.67 | $619.28 |
| P7 | $0.6348 | 0 | $0.0000 | $0.1000 | $0.7348 | $618.67 | $619.40 |
| P8 | $0.5515 | 0 | $0.0000 | $0.1000 | $0.6515 | $618.67 | $619.32 |
| P9 | $1.61 | 0 | $0.0000 | $0.1000 | $1.71 | $1130.67 | $1132.38 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 73.0% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.2% |
| P4 | 46.4% | 0.0% | 0.0% | — | — | 68.8% |
| P5 | 46.4% | 30.9% | 90.7% | — | — | 73.7% |
| P7 | 46.4% | 30.9% | 90.7% | — | — | 61.7% |
| P8 | 46.4% | 30.9% | 90.7% | — | — | 69.6% |
| P9 | 72.9% | 56.5% | 93.3% | — | — | 92.9% |

P1 EM is 0.497 at $0.9133 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 73.0% against P1.

P5 (Jev decisions) EM 0.467 at $619.28/1k; P9 (same stages, cheap LLM) EM 0.313 at $1132.38/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.513, $0.2464/1k. P3 keeps 1383 tokens, EM 0.503, $0.3865/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2464 | $0.9133 | $0.3865 | $619.28 | $619.32 | $1132.38 |
| Jev price ×2 | $0.2464 | $0.9133 | $0.5265 | $619.74 | $619.81 | $1132.38 |
| Jev price ×5 | $0.2464 | $0.9133 | $0.9466 | $621.10 | $621.28 | $1132.38 |
| Jev price ×10 | $0.2464 | $0.9133 | $1.65 | $623.36 | $623.73 | $1132.38 |
| human handoff $0.5000 | $0.2464 | $0.9133 | $0.3865 | $155.28 | $155.32 | $284.38 |
| human handoff $2.00 | $0.2464 | $0.9133 | $0.3865 | $619.28 | $619.32 | $1132.38 |
| human handoff $5.00 | $0.2464 | $0.9133 | $0.3865 | $1547.28 | $1547.32 | $2828.38 |


## Block C matrix, 2Wiki expansion

Report: `results/blockC/report_2wiki.md`
 · Fields: `runs/cx_2wiki_* traces`

### Block C — RAG cost, 2wiki expansion

2WikiMultihopQA (validation split, stratified by question type: compositional, comparison, bridge-comparison, inference), with 10-passage pools like HotpotQA, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter (bridge prompt) keeps P(true) ≥ 0.5, abstention hands off below P(sufficient) 0.3, and P6 sends a question to G-large when P(large) ≥ 0.45 on the `multi_hop` question. These values come from `calibration_2wiki.md` (2wiki dev split only).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $7.32.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

#### large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $3.08 | $3.18 | $0.0067 | 0.593 | 0.691 | — | 0.0% | 0.0% | 0.0% | 879 |
| P1 | $3.66 | $3.76 | $0.0080 | 0.590 | 0.696 | — | 0.0% | 0.0% | 15.6% | 879 |
| P2 | $3.07 | $3.17 | $0.0068 | 0.587 | 0.692 | — | 0.0% | 0.0% | 0.0% | 879 |
| P3 | $3.19 | $3.29 | $0.0071 | 0.577 | 0.682 | — | 0.0% | 0.0% | 3.6% | 879 |
| P3-open | $3.18 | $3.28 | $0.0068 | 0.600 | 0.699 | — | 0.0% | 0.0% | 3.3% | 879 |
| P4 | $2.38 | $2.48 | $0.0057 | 0.540 | 0.647 | — | 0.0% | 0.0% | 14.6% | 531 |
| P4-open | $0.8410 | $0.9410 | $0.0294 | 0.040 | 0.081 | — | 0.0% | 0.0% | 27.1% | 64 |
| P5 | $2.05 | $615.48 | $1.45 | 0.530 | 0.630 | — | 15.7% | 90.7% | 18.7% | 531 |
| P7 | $2.17 | $615.61 | $1.45 | 0.530 | 0.630 | 31.2% | 15.7% | 90.7% | 17.7% | 531 |
| P8 | $2.09 | $615.52 | $1.45 | 0.530 | 0.630 | 86.2% | 15.7% | 90.7% | 18.4% | 531 |
| P9 | $1.68 | $1628.44 | $13.28 | 0.153 | 0.180 | — | 76.7% | 100.0% | 79.6% | 275 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.003 | (-0.040, +0.030) |
| P2 | 300 | -0.007 | (-0.043, +0.027) |
| P3 | 300 | -0.017 | (-0.053, +0.023) |
| P3-open | 300 | +0.007 | (-0.030, +0.047) |
| P4 | 300 | -0.053 | (-0.097, -0.010) |
| P4-open | 300 | -0.553 | (-0.610, -0.497) |
| P5 | 300 | -0.063 | (-0.107, -0.020) |
| P7 | 300 | -0.063 | (-0.107, -0.020) |
| P8 | 300 | -0.063 | (-0.107, -0.020) |
| P9 | 300 | -0.440 | (-0.500, -0.377) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $3.08 | 0 | $0.0000 | $0.1000 | $3.18 | $0.0000 | $3.18 |
| P1 | $3.66 | 0 | $0.0000 | $0.1000 | $3.76 | $0.0000 | $3.76 |
| P2 | $3.07 | 638 | $0.1782 | $0.1000 | $3.35 | $0.0000 | $3.35 |
| P3 | $3.19 | 0 | $0.0000 | $0.1000 | $3.29 | $0.0000 | $3.29 |
| P3-open | $3.18 | 0 | $0.0000 | $0.1000 | $3.28 | $0.0000 | $3.28 |
| P4 | $2.38 | 0 | $0.0000 | $0.1000 | $2.48 | $0.0000 | $2.48 |
| P4-open | $0.8410 | 0 | $0.0000 | $0.1000 | $0.9410 | $0.0000 | $0.9410 |
| P5 | $2.05 | 0 | $0.0000 | $0.1000 | $2.15 | $613.33 | $615.48 |
| P7 | $2.17 | 0 | $0.0000 | $0.1000 | $2.27 | $613.33 | $615.61 |
| P8 | $2.09 | 0 | $0.0000 | $0.1000 | $2.19 | $613.33 | $615.52 |
| P9 | $1.68 | 0 | $0.0000 | $0.1000 | $1.78 | $1626.67 | $1628.44 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 15.6% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.6% |
| P3-open | 0.0% | 0.0% | 0.0% | — | — | 3.3% |
| P4 | 39.5% | 0.0% | 0.0% | — | — | 14.6% |
| P4-open | 92.7% | 0.0% | 0.0% | — | — | 27.1% |
| P5 | 39.5% | 30.7% | 90.7% | — | — | 18.7% |
| P7 | 39.5% | 30.7% | 90.7% | — | — | 17.7% |
| P8 | 39.5% | 30.7% | 90.7% | — | — | 18.4% |
| P9 | 68.7% | 81.3% | 100.0% | — | — | 79.6% |

P1 EM is 0.590 at $3.76 per 1k queries. The cheapest pipeline within 2 EM points is P2, saving 15.5% against P1.

P5 (Jev decisions) EM 0.530 at $615.48/1k; P9 (same stages, cheap LLM) EM 0.153 at $1628.44/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.593, $3.18/1k. P3 keeps 879 tokens, EM 0.577, $3.29/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $3.18 | $3.76 | $3.29 | $615.48 | $615.52 | $1628.44 |
| Jev price ×2 | $3.18 | $3.76 | $3.41 | $615.89 | $615.96 | $1628.44 |
| Jev price ×5 | $3.18 | $3.76 | $3.77 | $617.09 | $617.28 | $1628.44 |
| Jev price ×10 | $3.18 | $3.76 | $4.36 | $619.11 | $619.48 | $1628.44 |
| human handoff $0.5000 | $3.18 | $3.76 | $3.29 | $155.48 | $155.52 | $408.44 |
| human handoff $2.00 | $3.18 | $3.76 | $3.29 | $615.48 | $615.52 | $1628.44 |
| human handoff $5.00 | $3.18 | $3.76 | $3.29 | $1535.48 | $1535.52 | $4068.44 |

#### routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.79 | $615.22 | $1.51 | 0.510 | 0.613 | — | 15.7% | 90.7% | 21.9% | 531 |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.79 | 0 | $0.0000 | $0.1000 | $1.89 | $613.33 | $615.22 |

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 30.7% | 90.7% | 13.1% | 0.020 | 21.9% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

##### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


#### small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1032 | $0.2032 | $0.0008 | 0.320 | 0.458 | — | 0.0% | 0.0% | 0.0% | 879 |
| P1 | $0.6898 | $0.7898 | $0.0032 | 0.313 | 0.492 | — | 0.0% | 0.0% | 74.3% | 879 |
| P2 | $0.1028 | $0.2028 | $0.0007 | 0.340 | 0.490 | — | 0.0% | 0.0% | 0.0% | 879 |
| P3 | $0.2216 | $0.3216 | $0.0013 | 0.307 | 0.447 | — | 0.0% | 0.0% | 36.9% | 879 |
| P4 | $0.4267 | $0.5267 | $0.0018 | 0.373 | 0.531 | — | 0.0% | 0.0% | 68.6% | 531 |
| P5 | $0.4570 | $613.89 | $2.30 | 0.333 | 0.484 | — | 15.7% | 90.7% | 72.3% | 531 |
| P7 | $0.5637 | $614.00 | $2.30 | 0.333 | 0.484 | 26.5% | 15.7% | 90.7% | 60.7% | 531 |
| P8 | $0.4901 | $613.92 | $2.30 | 0.333 | 0.484 | 72.7% | 15.7% | 90.7% | 68.3% | 531 |
| P9 | $1.42 | $1628.19 | $22.61 | 0.090 | 0.154 | — | 76.7% | 100.0% | 92.9% | 275 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.007 | (-0.043, +0.030) |
| P2 | 300 | +0.020 | (-0.023, +0.060) |
| P3 | 300 | -0.013 | (-0.053, +0.027) |
| P4 | 300 | +0.053 | (+0.010, +0.097) |
| P5 | 300 | +0.013 | (-0.033, +0.063) |
| P7 | 300 | +0.013 | (-0.033, +0.063) |
| P8 | 300 | +0.013 | (-0.033, +0.063) |
| P9 | 300 | -0.230 | (-0.290, -0.173) |

##### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1032 | 0 | $0.0000 | $0.1000 | $0.2032 | $0.0000 | $0.2032 |
| P1 | $0.6898 | 0 | $0.0000 | $0.1000 | $0.7898 | $0.0000 | $0.7898 |
| P2 | $0.1028 | 638 | $0.1782 | $0.1000 | $0.3810 | $0.0000 | $0.3810 |
| P3 | $0.2216 | 0 | $0.0000 | $0.1000 | $0.3216 | $0.0000 | $0.3216 |
| P4 | $0.4267 | 0 | $0.0000 | $0.1000 | $0.5267 | $0.0000 | $0.5267 |
| P5 | $0.4570 | 0 | $0.0000 | $0.1000 | $0.5570 | $613.33 | $613.89 |
| P7 | $0.5637 | 0 | $0.0000 | $0.1000 | $0.6637 | $613.33 | $614.00 |
| P8 | $0.4901 | 0 | $0.0000 | $0.1000 | $0.5901 | $613.33 | $613.92 |
| P9 | $1.42 | 0 | $0.0000 | $0.1000 | $1.52 | $1626.67 | $1628.19 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

##### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 74.3% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.9% |
| P4 | 39.5% | 0.0% | 0.0% | — | — | 68.6% |
| P5 | 39.5% | 30.7% | 90.7% | — | — | 72.3% |
| P7 | 39.5% | 30.7% | 90.7% | — | — | 60.7% |
| P8 | 39.5% | 30.7% | 90.7% | — | — | 68.3% |
| P9 | 68.7% | 81.3% | 100.0% | — | — | 92.9% |

P1 EM is 0.313 at $0.7898 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 74.3% against P1.

P5 (Jev decisions) EM 0.333 at $613.89/1k; P9 (same stages, cheap LLM) EM 0.090 at $1628.19/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.320, $0.2032/1k. P3 keeps 879 tokens, EM 0.307, $0.3216/1k.

##### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2032 | $0.7898 | $0.3216 | $613.89 | $613.92 | $1628.19 |
| Jev price ×2 | $0.2032 | $0.7898 | $0.4405 | $614.29 | $614.36 | $1628.19 |
| Jev price ×5 | $0.2032 | $0.7898 | $0.7969 | $615.50 | $615.67 | $1628.19 |
| Jev price ×10 | $0.2032 | $0.7898 | $1.39 | $617.52 | $617.85 | $1628.19 |
| human handoff $0.5000 | $0.2032 | $0.7898 | $0.3216 | $153.89 | $153.92 | $408.19 |
| human handoff $2.00 | $0.2032 | $0.7898 | $0.3216 | $613.89 | $613.92 | $1628.19 |
| human handoff $5.00 | $0.2032 | $0.7898 | $0.3216 | $1533.89 | $1533.92 | $4068.19 |



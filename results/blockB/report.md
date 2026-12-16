# Block B — Jev vs LLM

V1 is the head-to-head comparison. Every model, Jev included, runs live on the same items. Quality counts invalid or failed outputs as wrong; the 95% CI resamples whole units (queries for a1/a2, answers for a5, examples otherwise) and recomputes the same metric. ECE and Brier are blank where the model returned no probabilities. An invalid first answer from an LLM was asked once more (variant V1-retry); `invalid` is after that retry, `invalid 1st try` before it.

## a1_rerank

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0324/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0224/1k (1x); its verdict is **equivalent (±0.05)**, Δ +0.010, MDD 0.028.

## a2_filter

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0218/1k. The cheapest LLM not significantly worse is anthropic/claude-sonnet-5.5 at $1.4993/1k (69x); its verdict is **inconclusive**, Δ -0.010, MDD 0.082.

## a3a

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0143/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0066/1k (0x); its verdict is **model better**, Δ +0.086, MDD 0.073.

## a3b

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0148/1k. The cheapest LLM not significantly worse is openai/gpt-oss-120b at $0.0179/1k (1x); its verdict is **equivalent (±0.05)**, Δ +0.013, MDD 0.056.

## a4_abstention

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0381/1k. The cheapest LLM not significantly worse is cloudflare/clef-flash at $0.0261/1k (1x); its verdict is **model better**, Δ +0.057, MDD 0.089.

## a5_groundedness

### V1 comparison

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

### Paired against Jev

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

### Variants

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

### Consistency and wording

| model | repeat flip | prob std | paraphrase flip | permutation flip |
|---|---:|---:|---:|---:|

Jev costs $0.0378/1k. The cheapest LLM not significantly worse is openai/gpt-oss-120b at $0.0428/1k (1x); its verdict is **model better**, Δ +0.329, MDD 0.157.


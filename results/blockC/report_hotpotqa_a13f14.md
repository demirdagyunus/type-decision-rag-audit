# Block C — RAG cost, hotpotqa expansion (tag a13f14)

Independent HotpotQA distractor test set: questions drawn from the A2 test split with the 100 questions of the original run removed, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter (bridge prompt) keeps P(true) ≥ 0.55, abstention hands off below P(sufficient) 0.25, and P6 sends a question to G-large when P(large) ≥ 0.05 on the `multi_hop` question. These values come from `calibration_hotpotqa.md` (hotpotqa dev split only).

Tag `a13f14`: pipelines with a `a13f14` rerun (P4, P5) are read from it, with the thresholds in the line above; every other pipeline is its untagged run, at the earlier thresholds.

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $10.33.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.807 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P1 | $5.05 | $5.15 | $0.0100 | 0.647 | 0.801 | — | 0.0% | 0.0% | 12.9% | 1383 |
| P2 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.802 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P3 | $4.53 | $4.63 | $0.0091 | 0.633 | 0.796 | — | 0.0% | 0.0% | 3.0% | 1383 |
| P3-open | $4.52 | $4.62 | $0.0091 | 0.633 | 0.785 | — | 0.0% | 0.0% | 2.8% | 1383 |
| P4 | $2.75 | $2.85 | $0.0055 | 0.647 | 0.798 | — | 0.0% | 0.0% | 14.2% | 681 |
| P4-open | $1.02 | $1.12 | $0.0041 | 0.343 | 0.437 | — | 0.0% | 0.0% | 26.0% | 127 |
| P5 | $2.47 | $407.90 | $0.8180 | 0.623 | 0.774 | — | 5.3% | 80.0% | 17.6% | 681 |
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
| P4 | 300 | -0.010 | (-0.030, +0.013) |
| P4-open | 300 | -0.313 | (-0.367, -0.260) |
| P5 | 300 | -0.033 | (-0.060, -0.007) |
| P7 | 300 | -0.103 | (-0.140, -0.063) |
| P8 | 300 | -0.103 | (-0.140, -0.063) |
| P9 | 300 | -0.297 | (-0.347, -0.243) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $4.39 | 0 | $0.0000 | $0.1000 | $4.49 | $0.0000 | $4.49 |
| P1 | $5.05 | 0 | $0.0000 | $0.1000 | $5.15 | $0.0000 | $5.15 |
| P2 | $4.39 | 619 | $0.1730 | $0.1000 | $4.66 | $0.0000 | $4.66 |
| P3 | $4.53 | 0 | $0.0000 | $0.1000 | $4.63 | $0.0000 | $4.63 |
| P3-open | $4.52 | 0 | $0.0000 | $0.1000 | $4.62 | $0.0000 | $4.62 |
| P4 | $2.75 | 0 | $0.0000 | $0.1000 | $2.85 | $0.0000 | $2.85 |
| P4-open | $1.02 | 0 | $0.0000 | $0.1000 | $1.12 | $0.0000 | $1.12 |
| P5 | $2.47 | 0 | $0.0000 | $0.1000 | $2.57 | $405.33 | $407.90 |
| P7 | $2.43 | 0 | $0.0000 | $0.1000 | $2.53 | $618.67 | $621.20 |
| P8 | $2.35 | 0 | $0.0000 | $0.1000 | $2.45 | $618.67 | $621.11 |
| P9 | $2.26 | 0 | $0.0000 | $0.1000 | $2.36 | $1130.67 | $1133.03 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 12.9% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.0% |
| P3-open | 0.0% | 0.0% | 0.0% | — | — | 2.8% |
| P4 | 50.8% | 0.0% | 0.0% | — | — | 14.2% |
| P4-open | 90.8% | 0.0% | 0.0% | — | — | 26.0% |
| P5 | 50.8% | 20.3% | 80.0% | — | — | 17.6% |
| P7 | 46.4% | 30.9% | 90.7% | — | — | 17.9% |
| P8 | 46.4% | 30.9% | 90.7% | — | — | 18.5% |
| P9 | 72.9% | 56.5% | 93.3% | — | — | 67.3% |

P1 EM is 0.647 at $5.15 per 1k queries. The cheapest pipeline within 2 EM points is P4, saving 44.7% against P1.

P5 (Jev decisions) EM 0.623 at $407.90/1k; P9 (same stages, cheap LLM) EM 0.360 at $1133.03/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.657, $4.49/1k. P3 keeps 1383 tokens, EM 0.633, $4.63/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.49 | $5.15 | $4.63 | $407.90 | $621.11 | $1133.03 |
| Jev price ×2 | $4.49 | $5.15 | $4.77 | $408.35 | $621.60 | $1133.03 |
| Jev price ×5 | $4.49 | $5.15 | $5.19 | $409.71 | $623.07 | $1133.03 |
| Jev price ×10 | $4.49 | $5.15 | $5.89 | $411.96 | $625.52 | $1133.03 |
| human handoff $0.5000 | $4.49 | $5.15 | $4.63 | $103.90 | $157.11 | $285.03 |
| human handoff $2.00 | $4.49 | $5.15 | $4.63 | $407.90 | $621.11 | $1133.03 |
| human handoff $5.00 | $4.49 | $5.15 | $4.63 | $1015.90 | $1549.11 | $2829.03 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $2.20 | $620.97 | $1.39 | 0.557 | 0.697 | — | 16.0% | 90.7% | 20.1% | 741 |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $2.20 | 0 | $0.0000 | $0.1000 | $2.30 | $618.67 | $620.97 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 30.9% | 90.7% | 6.9% | 0.067 | 20.1% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1464 | $0.2464 | $0.0006 | 0.513 | 0.677 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P1 | $0.8133 | $0.9133 | $0.0023 | 0.497 | 0.669 | — | 0.0% | 0.0% | 73.0% | 1383 |
| P2 | $0.1465 | $0.2465 | $0.0006 | 0.513 | 0.686 | — | 0.0% | 0.0% | 0.0% | 1383 |
| P3 | $0.2865 | $0.3865 | $0.0010 | 0.503 | 0.677 | — | 0.0% | 0.0% | 36.2% | 1383 |
| P4 | $0.4811 | $0.5811 | $0.0013 | 0.540 | 0.716 | — | 0.0% | 0.0% | 69.5% | 681 |
| P5 | $0.5179 | $405.95 | $0.9821 | 0.517 | 0.690 | — | 5.3% | 80.0% | 73.0% | 681 |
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
| P5 | 300 | +0.003 | (-0.037, +0.040) |
| P7 | 300 | -0.047 | (-0.090, -0.003) |
| P8 | 300 | -0.047 | (-0.090, -0.003) |
| P9 | 300 | -0.200 | (-0.253, -0.140) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1464 | 0 | $0.0000 | $0.1000 | $0.2464 | $0.0000 | $0.2464 |
| P1 | $0.8133 | 0 | $0.0000 | $0.1000 | $0.9133 | $0.0000 | $0.9133 |
| P2 | $0.1465 | 619 | $0.1730 | $0.1000 | $0.4194 | $0.0000 | $0.4194 |
| P3 | $0.2865 | 0 | $0.0000 | $0.1000 | $0.3865 | $0.0000 | $0.3865 |
| P4 | $0.4811 | 0 | $0.0000 | $0.1000 | $0.5811 | $0.0000 | $0.5811 |
| P5 | $0.5179 | 0 | $0.0000 | $0.1000 | $0.6179 | $405.33 | $405.95 |
| P7 | $0.6348 | 0 | $0.0000 | $0.1000 | $0.7348 | $618.67 | $619.40 |
| P8 | $0.5515 | 0 | $0.0000 | $0.1000 | $0.6515 | $618.67 | $619.32 |
| P9 | $1.61 | 0 | $0.0000 | $0.1000 | $1.71 | $1130.67 | $1132.38 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 73.0% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.2% |
| P4 | 50.8% | 0.0% | 0.0% | — | — | 69.5% |
| P5 | 50.8% | 20.3% | 80.0% | — | — | 73.0% |
| P7 | 46.4% | 30.9% | 90.7% | — | — | 61.7% |
| P8 | 46.4% | 30.9% | 90.7% | — | — | 69.6% |
| P9 | 72.9% | 56.5% | 93.3% | — | — | 92.9% |

P1 EM is 0.497 at $0.9133 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 73.0% against P1.

P5 (Jev decisions) EM 0.517 at $405.95/1k; P9 (same stages, cheap LLM) EM 0.313 at $1132.38/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.513, $0.2464/1k. P3 keeps 1383 tokens, EM 0.503, $0.3865/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2464 | $0.9133 | $0.3865 | $405.95 | $619.32 | $1132.38 |
| Jev price ×2 | $0.2464 | $0.9133 | $0.5265 | $406.40 | $619.81 | $1132.38 |
| Jev price ×5 | $0.2464 | $0.9133 | $0.9466 | $407.75 | $621.28 | $1132.38 |
| Jev price ×10 | $0.2464 | $0.9133 | $1.65 | $410.01 | $623.73 | $1132.38 |
| human handoff $0.5000 | $0.2464 | $0.9133 | $0.3865 | $101.95 | $155.32 | $284.38 |
| human handoff $2.00 | $0.2464 | $0.9133 | $0.3865 | $405.95 | $619.32 | $1132.38 |
| human handoff $5.00 | $0.2464 | $0.9133 | $0.3865 | $1013.95 | $1547.32 | $2828.38 |


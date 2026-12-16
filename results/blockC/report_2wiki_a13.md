# Block C — RAG cost, 2wiki expansion (tag a13)

2WikiMultihopQA (validation split, stratified by question type: compositional, comparison, bridge-comparison, inference), with 10-passage pools like HotpotQA, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter (bridge prompt) keeps P(true) ≥ 0.5, abstention hands off below P(sufficient) 0.11, and P6 sends a question to G-large when P(large) ≥ 0.45 on the `multi_hop` question. These values come from `calibration_2wiki.md` (2wiki dev split only).

Tag `a13`: pipelines with a `a13` rerun (P5, P6, P7, P8) are read from it, with the thresholds in the line above; every other pipeline is its untagged run, at the earlier thresholds.

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $7.74.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $3.08 | $3.18 | $0.0067 | 0.593 | 0.691 | — | 0.0% | 0.0% | 0.0% | 879 |
| P1 | $3.66 | $3.76 | $0.0080 | 0.590 | 0.696 | — | 0.0% | 0.0% | 15.6% | 879 |
| P2 | $3.07 | $3.17 | $0.0068 | 0.587 | 0.692 | — | 0.0% | 0.0% | 0.0% | 879 |
| P3 | $3.19 | $3.29 | $0.0071 | 0.577 | 0.682 | — | 0.0% | 0.0% | 3.6% | 879 |
| P3-open | $3.18 | $3.28 | $0.0068 | 0.600 | 0.699 | — | 0.0% | 0.0% | 3.3% | 879 |
| P4 | $2.38 | $2.48 | $0.0057 | 0.540 | 0.647 | — | 0.0% | 0.0% | 14.6% | 531 |
| P4-open | $0.8410 | $0.9410 | $0.0294 | 0.040 | 0.081 | — | 0.0% | 0.0% | 27.1% | 64 |
| P5 | $2.24 | $407.68 | $0.9437 | 0.540 | 0.646 | — | 6.0% | 77.3% | 17.2% | 531 |
| P7 | $2.39 | $407.82 | $0.9440 | 0.540 | 0.646 | 28.1% | 6.0% | 77.3% | 16.2% | 531 |
| P8 | $2.29 | $407.72 | $0.9438 | 0.540 | 0.646 | 80.3% | 6.0% | 77.3% | 16.9% | 531 |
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
| P5 | 300 | -0.053 | (-0.097, -0.010) |
| P7 | 300 | -0.053 | (-0.097, -0.010) |
| P8 | 300 | -0.053 | (-0.097, -0.010) |
| P9 | 300 | -0.440 | (-0.500, -0.377) |

### Cost breakdown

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
| P5 | $2.24 | 0 | $0.0000 | $0.1000 | $2.34 | $405.33 | $407.68 |
| P7 | $2.39 | 0 | $0.0000 | $0.1000 | $2.49 | $405.33 | $407.82 |
| P8 | $2.29 | 0 | $0.0000 | $0.1000 | $2.39 | $405.33 | $407.72 |
| P9 | $1.68 | 0 | $0.0000 | $0.1000 | $1.78 | $1626.67 | $1628.44 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 15.6% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.6% |
| P3-open | 0.0% | 0.0% | 0.0% | — | — | 3.3% |
| P4 | 39.5% | 0.0% | 0.0% | — | — | 14.6% |
| P4-open | 92.7% | 0.0% | 0.0% | — | — | 27.1% |
| P5 | 39.5% | 20.3% | 77.3% | — | — | 17.2% |
| P7 | 39.5% | 20.3% | 77.3% | — | — | 16.2% |
| P8 | 39.5% | 20.3% | 77.3% | — | — | 16.9% |
| P9 | 68.7% | 81.3% | 100.0% | — | — | 79.6% |

P1 EM is 0.590 at $3.76 per 1k queries. The cheapest pipeline within 2 EM points is P2, saving 15.5% against P1.

P5 (Jev decisions) EM 0.540 at $407.68/1k; P9 (same stages, cheap LLM) EM 0.153 at $1628.44/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.593, $3.18/1k. P3 keeps 879 tokens, EM 0.577, $3.29/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $3.18 | $3.76 | $3.29 | $407.68 | $407.72 | $1628.44 |
| Jev price ×2 | $3.18 | $3.76 | $3.41 | $408.08 | $408.17 | $1628.44 |
| Jev price ×5 | $3.18 | $3.76 | $3.77 | $409.29 | $409.50 | $1628.44 |
| Jev price ×10 | $3.18 | $3.76 | $4.36 | $411.30 | $411.73 | $1628.44 |
| human handoff $0.5000 | $3.18 | $3.76 | $3.29 | $103.68 | $103.72 | $408.44 |
| human handoff $2.00 | $3.18 | $3.76 | $3.29 | $407.68 | $407.72 | $1628.44 |
| human handoff $5.00 | $3.18 | $3.76 | $3.29 | $1015.68 | $1015.72 | $4068.44 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.92 | $407.35 | $0.9792 | 0.520 | 0.628 | — | 6.0% | 77.3% | 20.5% | 531 |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.92 | 0 | $0.0000 | $0.1000 | $2.02 | $405.33 | $407.35 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 20.3% | 77.3% | 15.1% | 0.020 | 20.5% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1032 | $0.2032 | $0.0008 | 0.320 | 0.458 | — | 0.0% | 0.0% | 0.0% | 879 |
| P1 | $0.6898 | $0.7898 | $0.0032 | 0.313 | 0.492 | — | 0.0% | 0.0% | 74.3% | 879 |
| P2 | $0.1028 | $0.2028 | $0.0007 | 0.340 | 0.490 | — | 0.0% | 0.0% | 0.0% | 879 |
| P3 | $0.2216 | $0.3216 | $0.0013 | 0.307 | 0.447 | — | 0.0% | 0.0% | 36.9% | 879 |
| P4 | $0.4267 | $0.5267 | $0.0018 | 0.373 | 0.531 | — | 0.0% | 0.0% | 68.6% | 531 |
| P5 | $0.4631 | $405.90 | $1.38 | 0.367 | 0.524 | — | 6.0% | 77.3% | 71.5% | 531 |
| P7 | $0.5819 | $406.02 | $1.38 | 0.367 | 0.524 | 25.8% | 6.0% | 77.3% | 59.1% | 531 |
| P8 | $0.5000 | $405.93 | $1.38 | 0.367 | 0.524 | 70.2% | 6.0% | 77.3% | 67.1% | 531 |
| P9 | $1.42 | $1628.19 | $22.61 | 0.090 | 0.154 | — | 76.7% | 100.0% | 92.9% | 275 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.007 | (-0.043, +0.030) |
| P2 | 300 | +0.020 | (-0.023, +0.060) |
| P3 | 300 | -0.013 | (-0.053, +0.027) |
| P4 | 300 | +0.053 | (+0.010, +0.097) |
| P5 | 300 | +0.047 | (+0.003, +0.090) |
| P7 | 300 | +0.047 | (+0.003, +0.090) |
| P8 | 300 | +0.047 | (+0.003, +0.090) |
| P9 | 300 | -0.230 | (-0.290, -0.173) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1032 | 0 | $0.0000 | $0.1000 | $0.2032 | $0.0000 | $0.2032 |
| P1 | $0.6898 | 0 | $0.0000 | $0.1000 | $0.7898 | $0.0000 | $0.7898 |
| P2 | $0.1028 | 638 | $0.1782 | $0.1000 | $0.3810 | $0.0000 | $0.3810 |
| P3 | $0.2216 | 0 | $0.0000 | $0.1000 | $0.3216 | $0.0000 | $0.3216 |
| P4 | $0.4267 | 0 | $0.0000 | $0.1000 | $0.5267 | $0.0000 | $0.5267 |
| P5 | $0.4631 | 0 | $0.0000 | $0.1000 | $0.5631 | $405.33 | $405.90 |
| P7 | $0.5819 | 0 | $0.0000 | $0.1000 | $0.6819 | $405.33 | $406.02 |
| P8 | $0.5000 | 0 | $0.0000 | $0.1000 | $0.6000 | $405.33 | $405.93 |
| P9 | $1.42 | 0 | $0.0000 | $0.1000 | $1.52 | $1626.67 | $1628.19 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 74.3% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.9% |
| P4 | 39.5% | 0.0% | 0.0% | — | — | 68.6% |
| P5 | 39.5% | 20.3% | 77.3% | — | — | 71.5% |
| P7 | 39.5% | 20.3% | 77.3% | — | — | 59.1% |
| P8 | 39.5% | 20.3% | 77.3% | — | — | 67.1% |
| P9 | 68.7% | 81.3% | 100.0% | — | — | 92.9% |

P1 EM is 0.313 at $0.7898 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 74.3% against P1.

P5 (Jev decisions) EM 0.367 at $405.90/1k; P9 (same stages, cheap LLM) EM 0.090 at $1628.19/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.320, $0.2032/1k. P3 keeps 879 tokens, EM 0.307, $0.3216/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2032 | $0.7898 | $0.3216 | $405.90 | $405.93 | $1628.19 |
| Jev price ×2 | $0.2032 | $0.7898 | $0.4405 | $406.30 | $406.37 | $1628.19 |
| Jev price ×5 | $0.2032 | $0.7898 | $0.7969 | $407.51 | $407.69 | $1628.19 |
| Jev price ×10 | $0.2032 | $0.7898 | $1.39 | $409.52 | $409.89 | $1628.19 |
| human handoff $0.5000 | $0.2032 | $0.7898 | $0.3216 | $101.90 | $101.93 | $408.19 |
| human handoff $2.00 | $0.2032 | $0.7898 | $0.3216 | $405.90 | $405.93 | $1628.19 |
| human handoff $5.00 | $0.2032 | $0.7898 | $0.3216 | $1013.90 | $1013.93 | $4068.19 |


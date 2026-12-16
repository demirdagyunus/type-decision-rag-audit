# Block C — RAG cost, 2wiki expansion

2WikiMultihopQA (validation split, stratified by question type: compositional, comparison, bridge-comparison, inference), with 10-passage pools like HotpotQA, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter keeps P(true) ≥ 0.2, abstention hands off below P(sufficient) 0.3, and P6 sends a question to G-large when P(large) ≥ 0.8 on the `multi_hop` question. These values come from `calibration_2wiki.md` (2wiki dev split only).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $5.97.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $3.08 | $3.18 | $0.0067 | 0.593 | 0.691 | — | 0.0% | 0.0% | 1237/1743 | 0.0% | 879 |
| P1 | $3.66 | $3.76 | $0.0080 | 0.590 | 0.696 | — | 0.0% | 0.0% | 7369/15847 | 15.6% | 879 |
| P2 | $3.07 | $3.17 | $0.0068 | 0.587 | 0.692 | — | 0.0% | 0.0% | 1796/3025 | 0.0% | 879 |
| P3 | $3.19 | $3.29 | $0.0071 | 0.577 | 0.682 | — | 0.0% | 0.0% | 1813/2311 | 3.6% | 879 |
| P4 | $1.99 | $2.09 | $0.0054 | 0.480 | 0.577 | — | 0.0% | 0.0% | 3488/5592 | 14.7% | 421 |
| P5 | $1.64 | $705.74 | $1.92 | 0.460 | 0.548 | — | 21.3% | 90.7% | 3680/5842 | 19.7% | 421 |
| P7 | $1.74 | $705.84 | $1.92 | 0.460 | 0.548 | 33.7% | 21.3% | 90.7% | 4531/7209 | 18.6% | 421 |
| P8 | $1.67 | $705.77 | $1.92 | 0.460 | 0.548 | 82.7% | 21.3% | 90.7% | 4027/6307 | 19.4% | 421 |
| P9 | $1.40 | $1654.84 | $13.79 | 0.150 | 0.172 | — | 78.7% | 98.7% | 18254/28732 | 80.0% | 139 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.003 | (-0.040, +0.030) |
| P2 | 300 | -0.007 | (-0.043, +0.027) |
| P3 | 300 | -0.017 | (-0.053, +0.023) |
| P4 | 300 | -0.113 | (-0.160, -0.070) |
| P5 | 300 | -0.133 | (-0.183, -0.087) |
| P7 | 300 | -0.133 | (-0.183, -0.087) |
| P8 | 300 | -0.133 | (-0.183, -0.087) |
| P9 | 300 | -0.443 | (-0.500, -0.390) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $3.08 | 0 | $0.0000 | $0.1000 | $3.18 | $0.0000 | $3.18 |
| P1 | $3.66 | 0 | $0.0000 | $0.1000 | $3.76 | $0.0000 | $3.76 |
| P2 | $3.07 | 638 | $0.1782 | $0.1000 | $3.35 | $0.0000 | $3.35 |
| P3 | $3.19 | 0 | $0.0000 | $0.1000 | $3.29 | $0.0000 | $3.29 |
| P4 | $1.99 | 0 | $0.0000 | $0.1000 | $2.09 | $0.0000 | $2.09 |
| P5 | $1.64 | 0 | $0.0000 | $0.1000 | $1.74 | $704.00 | $705.74 |
| P7 | $1.74 | 0 | $0.0000 | $0.1000 | $1.84 | $704.00 | $705.84 |
| P8 | $1.67 | 0 | $0.0000 | $0.1000 | $1.77 | $704.00 | $705.77 |
| P9 | $1.40 | 0 | $0.0000 | $0.1000 | $1.50 | $1653.33 | $1654.84 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 15.6% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.6% |
| P4 | 52.0% | 0.0% | 0.0% | — | — | 14.7% |
| P5 | 52.0% | 35.2% | 90.7% | — | — | 19.7% |
| P7 | 52.0% | 35.2% | 90.7% | — | — | 18.6% |
| P8 | 52.0% | 35.2% | 90.7% | — | — | 19.4% |
| P9 | 84.2% | 82.7% | 98.7% | — | — | 80.0% |

P1 EM is 0.590 at $3.76 per 1k queries. The cheapest pipeline within 2 EM points is P2, saving 15.5% against P1.

P5 (Jev decisions) EM 0.460 at $705.74/1k; P9 (same stages, cheap LLM) EM 0.150 at $1654.84/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.593, $3.18/1k. P3 keeps 879 tokens, EM 0.577, $3.29/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $3.18 | $3.76 | $3.29 | $705.74 | $705.77 | $1654.84 |
| Jev price ×2 | $3.18 | $3.76 | $3.41 | $706.08 | $706.15 | $1654.84 |
| Jev price ×5 | $3.18 | $3.76 | $3.77 | $707.11 | $707.27 | $1654.84 |
| Jev price ×10 | $3.18 | $3.76 | $4.36 | $708.83 | $709.14 | $1654.84 |
| human handoff $0.5000 | $3.18 | $3.76 | $3.29 | $177.74 | $177.77 | $414.84 |
| human handoff $2.00 | $3.18 | $3.76 | $3.29 | $705.74 | $705.77 | $1654.84 |
| human handoff $5.00 | $3.18 | $3.76 | $3.29 | $1761.74 | $1761.77 | $4134.84 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.09 | $705.19 | $2.13 | 0.413 | 0.506 | — | 21.3% | 90.7% | 3726/6051 | 29.7% | 421 |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.09 | 0 | $0.0000 | $0.1000 | $1.19 | $704.00 | $705.19 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 35.2% | 90.7% | 38.7% | 0.047 | 29.7% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1032 | $0.2032 | $0.0008 | 0.320 | 0.458 | — | 0.0% | 0.0% | 538/1259 | 0.0% | 879 |
| P1 | $0.6898 | $0.7898 | $0.0032 | 0.313 | 0.492 | — | 0.0% | 0.0% | 11606/17633 | 74.3% | 879 |
| P2 | $0.1028 | $0.2028 | $0.0007 | 0.340 | 0.490 | — | 0.0% | 0.0% | 3385/8290 | 0.0% | 879 |
| P3 | $0.2216 | $0.3216 | $0.0013 | 0.307 | 0.447 | — | 0.0% | 0.0% | 1068/1681 | 36.9% | 879 |
| P4 | $0.3611 | $0.4611 | $0.0015 | 0.397 | 0.530 | — | 0.0% | 0.0% | 2705/4737 | 66.7% | 421 |
| P5 | $0.3854 | $704.49 | $2.67 | 0.330 | 0.461 | — | 21.3% | 90.7% | 3055/5130 | 70.7% | 421 |
| P7 | $0.4676 | $704.57 | $2.67 | 0.330 | 0.461 | 32.1% | 21.3% | 90.7% | 3992/6329 | 60.5% | 421 |
| P8 | $0.4116 | $704.51 | $2.67 | 0.330 | 0.461 | 70.8% | 21.3% | 90.7% | 3400/5568 | 67.1% | 421 |
| P9 | $1.21 | $1654.64 | $22.16 | 0.093 | 0.146 | — | 78.7% | 98.7% | 18812/31147 | 91.9% | 139 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.007 | (-0.043, +0.030) |
| P2 | 300 | +0.020 | (-0.023, +0.060) |
| P3 | 300 | -0.013 | (-0.053, +0.027) |
| P4 | 300 | +0.077 | (+0.030, +0.123) |
| P5 | 300 | +0.010 | (-0.040, +0.057) |
| P7 | 300 | +0.010 | (-0.040, +0.057) |
| P8 | 300 | +0.010 | (-0.040, +0.057) |
| P9 | 300 | -0.227 | (-0.283, -0.173) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1032 | 0 | $0.0000 | $0.1000 | $0.2032 | $0.0000 | $0.2032 |
| P1 | $0.6898 | 0 | $0.0000 | $0.1000 | $0.7898 | $0.0000 | $0.7898 |
| P2 | $0.1028 | 638 | $0.1782 | $0.1000 | $0.3810 | $0.0000 | $0.3810 |
| P3 | $0.2216 | 0 | $0.0000 | $0.1000 | $0.3216 | $0.0000 | $0.3216 |
| P4 | $0.3611 | 0 | $0.0000 | $0.1000 | $0.4611 | $0.0000 | $0.4611 |
| P5 | $0.3854 | 0 | $0.0000 | $0.1000 | $0.4854 | $704.00 | $704.49 |
| P7 | $0.4676 | 0 | $0.0000 | $0.1000 | $0.5676 | $704.00 | $704.57 |
| P8 | $0.4116 | 0 | $0.0000 | $0.1000 | $0.5116 | $704.00 | $704.51 |
| P9 | $1.21 | 0 | $0.0000 | $0.1000 | $1.31 | $1653.33 | $1654.64 |

P2 compute $/1k at each rate: laptop_amortised $0.0177, cloud_cpu_c7i_2xlarge $0.0633, cloud_gpu_g5_xlarge $0.1782.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 74.3% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.9% |
| P4 | 52.0% | 0.0% | 0.0% | — | — | 66.7% |
| P5 | 52.0% | 35.2% | 90.7% | — | — | 70.7% |
| P7 | 52.0% | 35.2% | 90.7% | — | — | 60.5% |
| P8 | 52.0% | 35.2% | 90.7% | — | — | 67.1% |
| P9 | 84.2% | 82.7% | 98.7% | — | — | 91.9% |

P1 EM is 0.313 at $0.7898 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 74.3% against P1.

P5 (Jev decisions) EM 0.330 at $704.49/1k; P9 (same stages, cheap LLM) EM 0.093 at $1654.64/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 879 context tokens, EM 0.320, $0.2032/1k. P3 keeps 879 tokens, EM 0.307, $0.3216/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2032 | $0.7898 | $0.3216 | $704.49 | $704.51 | $1654.64 |
| Jev price ×2 | $0.2032 | $0.7898 | $0.4405 | $704.83 | $704.88 | $1654.64 |
| Jev price ×5 | $0.2032 | $0.7898 | $0.7969 | $705.86 | $705.99 | $1654.64 |
| Jev price ×10 | $0.2032 | $0.7898 | $1.39 | $707.57 | $707.84 | $1654.64 |
| human handoff $0.5000 | $0.2032 | $0.7898 | $0.3216 | $176.49 | $176.51 | $414.64 |
| human handoff $2.00 | $0.2032 | $0.7898 | $0.3216 | $704.49 | $704.51 | $1654.64 |
| human handoff $5.00 | $0.2032 | $0.7898 | $0.3216 | $1760.49 | $1760.51 | $4134.64 |


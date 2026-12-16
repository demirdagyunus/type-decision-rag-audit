# Block C — RAG cost, hotpotqa expansion

Independent HotpotQA distractor test set: questions drawn from the A2 test split with the 100 questions of the original run removed, plus gold-removed copies as unanswerable items.

Reranked context is top-10 against top-10 for P0. Rerank score: relevance. Filter keeps P(true) ≥ 0.3, abstention hands off below P(sufficient) 0.25, and P6 sends a question to G-large when P(large) ≥ 0.4 on the `multi_hop` question. These values come from `calibration_hotpotqa.md` (hotpotqa dev split only).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $8.02.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.807 | — | 0.0% | 0.0% | 1281/1696 | 0.0% | 1383 |
| P1 | $5.05 | $5.15 | $0.0100 | 0.647 | 0.801 | — | 0.0% | 0.0% | 6772/12862 | 12.9% | 1383 |
| P2 | $4.39 | $4.49 | $0.0085 | 0.657 | 0.802 | — | 0.0% | 0.0% | 1811/2528 | 0.0% | 1383 |
| P3 | $4.53 | $4.63 | $0.0091 | 0.633 | 0.796 | — | 0.0% | 0.0% | 1874/2400 | 3.0% | 1383 |
| P4 | $1.76 | $1.86 | $0.0038 | 0.603 | 0.750 | — | 0.0% | 0.0% | 3570/5663 | 18.9% | 365 |
| P5 | $1.59 | $455.03 | $0.9695 | 0.587 | 0.731 | — | 8.3% | 80.0% | 3928/6107 | 22.6% | 365 |
| P7 | $1.68 | $455.11 | $0.9697 | 0.587 | 0.731 | 44.5% | 8.3% | 80.0% | 5055/7614 | 21.6% | 365 |
| P8 | $1.62 | $455.05 | $0.9696 | 0.587 | 0.731 | 85.9% | 8.3% | 80.0% | 4301/6515 | 22.3% | 365 |
| P9 | $1.81 | $1255.25 | $5.74 | 0.273 | 0.357 | — | 54.3% | 96.0% | 17958/27012 | 71.8% | 208 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.010 | (-0.033, +0.010) |
| P2 | 300 | +0.000 | (-0.023, +0.023) |
| P3 | 300 | -0.023 | (-0.047, +0.000) |
| P4 | 300 | -0.053 | (-0.083, -0.023) |
| P5 | 300 | -0.070 | (-0.103, -0.037) |
| P7 | 300 | -0.070 | (-0.103, -0.037) |
| P8 | 300 | -0.070 | (-0.103, -0.037) |
| P9 | 300 | -0.383 | (-0.437, -0.327) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $4.39 | 0 | $0.0000 | $0.1000 | $4.49 | $0.0000 | $4.49 |
| P1 | $5.05 | 0 | $0.0000 | $0.1000 | $5.15 | $0.0000 | $5.15 |
| P2 | $4.39 | 619 | $0.1730 | $0.1000 | $4.66 | $0.0000 | $4.66 |
| P3 | $4.53 | 0 | $0.0000 | $0.1000 | $4.63 | $0.0000 | $4.63 |
| P4 | $1.76 | 0 | $0.0000 | $0.1000 | $1.86 | $0.0000 | $1.86 |
| P5 | $1.59 | 0 | $0.0000 | $0.1000 | $1.69 | $453.33 | $455.03 |
| P7 | $1.68 | 0 | $0.0000 | $0.1000 | $1.78 | $453.33 | $455.11 |
| P8 | $1.62 | 0 | $0.0000 | $0.1000 | $1.72 | $453.33 | $455.05 |
| P9 | $1.81 | 0 | $0.0000 | $0.1000 | $1.91 | $1253.33 | $1255.25 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 12.9% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 3.0% |
| P4 | 73.6% | 0.0% | 0.0% | — | — | 18.9% |
| P5 | 73.6% | 22.7% | 80.0% | — | — | 22.6% |
| P7 | 73.6% | 22.7% | 80.0% | — | — | 21.6% |
| P8 | 73.6% | 22.7% | 80.0% | — | — | 22.3% |
| P9 | 84.9% | 62.7% | 96.0% | — | — | 71.8% |

P1 EM is 0.647 at $5.15 per 1k queries. The cheapest pipeline within 2 EM points is P2, saving 12.9% against P1.

P5 (Jev decisions) EM 0.587 at $455.03/1k; P9 (same stages, cheap LLM) EM 0.273 at $1255.25/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.657, $4.49/1k. P3 keeps 1383 tokens, EM 0.633, $4.63/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.49 | $5.15 | $4.63 | $455.03 | $455.05 | $1255.25 |
| Jev price ×2 | $4.49 | $5.15 | $4.77 | $455.41 | $455.46 | $1255.25 |
| Jev price ×5 | $4.49 | $5.15 | $5.19 | $456.56 | $456.69 | $1255.25 |
| Jev price ×10 | $4.49 | $5.15 | $5.89 | $458.47 | $458.74 | $1255.25 |
| human handoff $0.5000 | $4.49 | $5.15 | $4.63 | $115.03 | $115.05 | $315.25 |
| human handoff $2.00 | $4.49 | $5.15 | $4.63 | $455.03 | $455.05 | $1255.25 |
| human handoff $5.00 | $4.49 | $5.15 | $4.63 | $1135.03 | $1135.05 | $3135.25 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.25 | $454.69 | $0.9856 | 0.577 | 0.720 | — | 8.3% | 80.0% | 4509/7625 | 29.1% | 365 |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.25 | 0 | $0.0000 | $0.1000 | $1.35 | $453.33 | $454.69 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 22.7% | 80.0% | 35.9% | 0.010 | 29.1% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1464 | $0.2464 | $0.0006 | 0.513 | 0.677 | — | 0.0% | 0.0% | 1251/6635 | 0.0% | 1383 |
| P1 | $0.8133 | $0.9133 | $0.0023 | 0.497 | 0.669 | — | 0.0% | 0.0% | 11224/12949 | 73.0% | 1383 |
| P2 | $0.1465 | $0.2465 | $0.0006 | 0.513 | 0.686 | — | 0.0% | 0.0% | 3578/6814 | 0.0% | 1383 |
| P3 | $0.2865 | $0.3865 | $0.0010 | 0.503 | 0.677 | — | 0.0% | 0.0% | 1816/4651 | 36.2% | 1383 |
| P4 | $0.3969 | $0.4969 | $0.0012 | 0.500 | 0.679 | — | 0.0% | 0.0% | 4702/7734 | 70.6% | 365 |
| P5 | $0.4233 | $453.86 | $1.21 | 0.470 | 0.644 | — | 8.3% | 80.0% | 4583/8088 | 73.2% | 365 |
| P7 | $0.5066 | $453.94 | $1.21 | 0.470 | 0.644 | 46.6% | 8.3% | 80.0% | 5733/10014 | 63.2% | 365 |
| P8 | $0.4500 | $453.88 | $1.21 | 0.470 | 0.644 | 84.1% | 8.3% | 80.0% | 4967/8682 | 69.6% | 365 |
| P9 | $1.39 | $1254.82 | $6.27 | 0.250 | 0.331 | — | 54.3% | 96.0% | 17993/26677 | 92.3% | 208 |

EM minus P0 on the same answerable questions (paired bootstrap 95% CI).

| pipeline | n | ΔEM | 95% CI |
|---|---:|---:|---|
| P1 | 300 | -0.017 | (-0.047, +0.017) |
| P2 | 300 | +0.000 | (-0.033, +0.033) |
| P3 | 300 | -0.010 | (-0.040, +0.023) |
| P4 | 300 | -0.013 | (-0.050, +0.023) |
| P5 | 300 | -0.043 | (-0.083, -0.007) |
| P7 | 300 | -0.043 | (-0.083, -0.007) |
| P8 | 300 | -0.043 | (-0.083, -0.007) |
| P9 | 300 | -0.263 | (-0.317, -0.203) |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P0 | $0.1464 | 0 | $0.0000 | $0.1000 | $0.2464 | $0.0000 | $0.2464 |
| P1 | $0.8133 | 0 | $0.0000 | $0.1000 | $0.9133 | $0.0000 | $0.9133 |
| P2 | $0.1465 | 619 | $0.1730 | $0.1000 | $0.4194 | $0.0000 | $0.4194 |
| P3 | $0.2865 | 0 | $0.0000 | $0.1000 | $0.3865 | $0.0000 | $0.3865 |
| P4 | $0.3969 | 0 | $0.0000 | $0.1000 | $0.4969 | $0.0000 | $0.4969 |
| P5 | $0.4233 | 0 | $0.0000 | $0.1000 | $0.5233 | $453.33 | $453.86 |
| P7 | $0.5066 | 0 | $0.0000 | $0.1000 | $0.6066 | $453.33 | $453.94 |
| P8 | $0.4500 | 0 | $0.0000 | $0.1000 | $0.5500 | $453.33 | $453.88 |
| P9 | $1.39 | 0 | $0.0000 | $0.1000 | $1.49 | $1253.33 | $1254.82 |

P2 compute $/1k at each rate: laptop_amortised $0.0172, cloud_cpu_c7i_2xlarge $0.0614, cloud_gpu_g5_xlarge $0.1730.

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 0.0% | 0.0% | 0.0% | — | — | 73.0% |
| P2 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 0.0% | 0.0% | 0.0% | — | — | 36.2% |
| P4 | 73.6% | 0.0% | 0.0% | — | — | 70.6% |
| P5 | 73.6% | 22.7% | 80.0% | — | — | 73.2% |
| P7 | 73.6% | 22.7% | 80.0% | — | — | 63.2% |
| P8 | 73.6% | 22.7% | 80.0% | — | — | 69.6% |
| P9 | 84.9% | 62.7% | 96.0% | — | — | 92.3% |

P1 EM is 0.497 at $0.9133 per 1k queries. The cheapest pipeline within 2 EM points is P0, saving 73.0% against P1.

P5 (Jev decisions) EM 0.470 at $453.86/1k; P9 (same stages, cheap LLM) EM 0.250 at $1254.82/1k. Both run the same stages, so the gap is the decision model.

P0 keeps 1383 context tokens, EM 0.513, $0.2464/1k. P3 keeps 1383 tokens, EM 0.503, $0.3865/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2464 | $0.9133 | $0.3865 | $453.86 | $453.88 | $1254.82 |
| Jev price ×2 | $0.2464 | $0.9133 | $0.5265 | $454.24 | $454.29 | $1254.82 |
| Jev price ×5 | $0.2464 | $0.9133 | $0.9466 | $455.39 | $455.52 | $1254.82 |
| Jev price ×10 | $0.2464 | $0.9133 | $1.65 | $457.30 | $457.57 | $1254.82 |
| human handoff $0.5000 | $0.2464 | $0.9133 | $0.3865 | $113.86 | $113.88 | $314.82 |
| human handoff $2.00 | $0.2464 | $0.9133 | $0.3865 | $453.86 | $453.88 | $1254.82 |
| human handoff $5.00 | $0.2464 | $0.9133 | $0.3865 | $1133.86 | $1133.88 | $3134.82 |


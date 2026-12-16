# Block C — RAG cost

Questions are HotpotQA distractor items: a pool of 10 passages stands in for top-50 retrieved then cut to top-10. NQ is not included, because it needs a Wikipedia index. Chunk counts of 20 or 50, chunk length, and the API versus self-hosted crossover are not measured. Local cross-encoder time is priced from the measured wall time in the cost breakdown, separately from API spend.

Reranked context is top-8 against top-10 for P0. Rerank score: relevance. Filter (standard prompt) keeps P(true) ≥ 0.3, abstention hands off below P(sufficient) 0.4, and P6 sends a question to G-large when P(large) ≥ 0.15 on the `multi_hop` question. These values come from `calibration.md` (A2 dev split).

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $2.81.

Latency is not reported here: stage results are shared across pipelines and many decision calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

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

### Cost breakdown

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

### Where the cost goes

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

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.53 | $4.43 | $3.89 | $545.46 | $545.49 | $1361.73 |
| Jev price ×2 | $4.53 | $4.43 | $4.03 | $545.81 | $545.85 | $1361.73 |
| Jev price ×5 | $4.53 | $4.43 | $4.45 | $546.84 | $546.96 | $1361.73 |
| Jev price ×10 | $4.53 | $4.43 | $5.15 | $548.57 | $548.80 | $1361.73 |
| human handoff $0.5000 | $4.53 | $4.43 | $3.89 | $137.46 | $137.49 | $341.73 |
| human handoff $2.00 | $4.53 | $4.43 | $3.89 | $545.46 | $545.49 | $1361.73 |
| human handoff $5.00 | $4.53 | $4.43 | $3.89 | $1361.46 | $1361.49 | $3401.73 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $1.33 | $545.43 | $1.10 | 0.620 | 0.712 | — | 12.0% | 88.0% | 24.9% | 334 |

### Cost breakdown

API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the Apple Silicon laptop (MPS) (the bge cross-encoder in P2), priced at the `cloud_gpu_g5_xlarge` rate ($1.006/h) as if that hardware were fully used. Retrieval is the assumed flat first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × $2.00.

| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | handoff $/1k | total $/1k |
|---|---:|---:|---:|---:|---:|---:|---:|
| P6 | $1.33 | 0 | $0.0000 | $0.1000 | $1.43 | $544.00 | $545.43 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 27.2% | 88.0% | 6.6% | 0.000 | 24.9% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so the full versus reranked context size is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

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

### Cost breakdown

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

### Where the cost goes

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

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2467 | $0.8882 | $0.3610 | $544.48 | $544.50 | $1361.38 |
| Jev price ×2 | $0.2467 | $0.8882 | $0.5010 | $544.82 | $544.87 | $1361.38 |
| Jev price ×5 | $0.2467 | $0.8882 | $0.9209 | $545.86 | $545.97 | $1361.38 |
| Jev price ×10 | $0.2467 | $0.8882 | $1.62 | $547.58 | $547.81 | $1361.38 |
| human handoff $0.5000 | $0.2467 | $0.8882 | $0.3610 | $136.48 | $136.50 | $341.38 |
| human handoff $2.00 | $0.2467 | $0.8882 | $0.3610 | $544.48 | $544.50 | $1361.38 |
| human handoff $5.00 | $0.2467 | $0.8882 | $0.3610 | $1360.48 | $1360.50 | $3401.38 |


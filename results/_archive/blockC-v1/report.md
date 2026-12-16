# Block C — RAG cost

Questions are HotpotQA distractor items: a pool of 10 passages stands in for top-50 retrieved then cut to top-10. NQ is not included, because it needs a Wikipedia index. Chunk counts of 20 or 50, chunk length, and the API versus self-hosted crossover are not measured; there is no GPU-hour price in these logs. Context size 5 versus 10 is P3 against P0.

Headline handoff cost is $2.00 per abstained query. Retrieval is $0.0001 per query. Logged non-cached API spend is $1.76.

Jev price rows replace logged Jev usage with input tokens times the list price times the multiplier. Human-handoff rows keep the logged usage cost.

## large

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $4.43 | $4.53 | $0.0086 | 0.660 | 0.811 | — | 0.0% | 0.0% | 1686/2281 | 0.0% | 1412 |
| P1 | $2.96 | $3.06 | $0.0061 | 0.630 | 0.783 | — | 0.0% | 0.0% | 1591/4875 | 21.8% | 672 |
| P2 | $2.38 | $2.48 | $0.0047 | 0.660 | 0.804 | — | 0.0% | 0.0% | 4723/11678 | 0.0% | 708 |
| P3 | $2.48 | $2.58 | $0.0063 | 0.510 | 0.633 | — | 0.0% | 0.0% | 1295/2137 | 5.4% | 692 |
| P4 | $1.10 | $1.20 | $0.0038 | 0.390 | 0.468 | — | 0.0% | 0.0% | 1299/1883 | 20.7% | 171 |
| P5 | $0.7203 | $1136.82 | $4.58 | 0.310 | 0.365 | — | 48.0% | 92.0% | 50/1696 | 33.0% | 171 |
| P7 | $0.7555 | $1136.86 | $4.58 | 0.310 | 0.365 | 42.6% | 48.0% | 92.0% | 50/2606 | 31.6% | 171 |
| P8 | $0.7320 | $1136.83 | $4.58 | 0.310 | 0.365 | 87.0% | 48.0% | 92.0% | 50/1934 | 32.5% | 171 |
| P9 | $1.41 | $1377.51 | $7.49 | 0.230 | 0.287 | — | 62.0% | 96.0% | 51/1707 | 70.2% | 180 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 52.4% | 0.0% | 0.0% | — | — | 21.8% |
| P2 | 49.8% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 51.0% | 0.0% | 0.0% | — | — | 5.4% |
| P4 | 87.9% | 0.0% | 0.0% | — | — | 20.7% |
| P5 | 87.9% | 56.8% | 92.0% | — | — | 33.0% |
| P7 | 87.9% | 56.8% | 92.0% | — | — | 31.6% |
| P8 | 87.9% | 56.8% | 92.0% | — | — | 32.5% |
| P9 | 87.2% | 68.8% | 96.0% | — | — | 70.2% |

P1 EM is 0.630 at $3.06 per 1k queries. No other pipeline is within 2 EM points of it.

P5 (Jev decisions) EM 0.310 at $1136.82/1k; P9 (same stages, cheap LLM) EM 0.230 at $1377.51/1k. The gap is the model, not the decision stages.

P0 keeps 1412 context tokens, EM 0.660, $4.53/1k. P3 keeps 692 tokens, EM 0.510, $2.58/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $4.53 | $3.06 | $2.58 | $1136.82 | $1136.83 | $1377.51 |
| Jev price ×2 | $4.53 | $3.06 | $2.72 | $1137.09 | $1137.11 | $1377.51 |
| Jev price ×5 | $4.53 | $3.06 | $3.14 | $1137.90 | $1137.96 | $1377.51 |
| Jev price ×10 | $4.53 | $3.06 | $3.84 | $1139.26 | $1139.37 | $1377.51 |
| human handoff $0.5000 | $4.53 | $3.06 | $2.58 | $284.82 | $284.83 | $345.51 |
| human handoff $2.00 | $4.53 | $3.06 | $2.58 | $1136.82 | $1136.83 | $1377.51 |
| human handoff $5.00 | $4.53 | $3.06 | $2.58 | $2840.82 | $2840.83 | $3441.51 |

## routed

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P6 | $0.2966 | $1136.40 | $4.44 | 0.320 | 0.372 | — | 48.0% | 92.0% | 2368/3937 | 71.2% | 171 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P6 | — | 56.8% | 92.0% | 100.0% | -0.010 | 71.2% |

P1 is not in this group.

P5 or P9 is missing, so the architecture control is incomplete.

P0 or P3 is missing, so context size 10 versus 5 is not available.

### Sensitivity ($/1k)

This group has none of P0, P1, P3, P5, P8 or P9.


## small

| pipeline | API $/1k | with handoff $/1k | $/correct | EM | F1 | faithful | false abs | true abs | p50/p95 ms | decision share | ctx tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | $0.1467 | $0.2467 | $0.0006 | 0.510 | 0.673 | — | 0.0% | 0.0% | 1308/3117 | 0.0% | 1412 |
| P1 | $0.7424 | $0.8424 | $0.0020 | 0.530 | 0.681 | — | 0.0% | 0.0% | 11671/16221 | 79.2% | 672 |
| P2 | $0.0785 | $0.1785 | $0.0004 | 0.540 | 0.691 | — | 0.0% | 0.0% | 3210/6153 | 0.0% | 708 |
| P3 | $0.2166 | $0.3166 | $0.0009 | 0.460 | 0.582 | — | 0.0% | 0.0% | 993/1564 | 44.2% | 692 |
| P4 | $0.2735 | $0.3735 | $0.0011 | 0.440 | 0.531 | — | 0.0% | 0.0% | 1993/3293 | 66.4% | 171 |
| P5 | $0.2850 | $1136.38 | $4.44 | 0.320 | 0.372 | — | 48.0% | 92.0% | 2240/3497 | 70.3% | 171 |
| P7 | $0.3178 | $1136.42 | $4.44 | 0.320 | 0.372 | 38.9% | 48.0% | 92.0% | 2802/5401 | 64.8% | 171 |
| P8 | $0.2961 | $1136.40 | $4.44 | 0.320 | 0.372 | 85.2% | 48.0% | 92.0% | 2579/4132 | 68.3% | 171 |
| P9 | $1.07 | $1377.17 | $9.06 | 0.190 | 0.258 | — | 62.0% | 96.0% | 13582/22121 | 90.5% | 180 |

### Where the cost goes

| pipeline | context token reduction vs P0 | abstained | true abstention | routed to G-small | quality loss vs large | decision share |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 0.0% | 0.0% | 0.0% | — | — | 0.0% |
| P1 | 52.4% | 0.0% | 0.0% | — | — | 79.2% |
| P2 | 49.8% | 0.0% | 0.0% | — | — | 0.0% |
| P3 | 51.0% | 0.0% | 0.0% | — | — | 44.2% |
| P4 | 87.9% | 0.0% | 0.0% | — | — | 66.4% |
| P5 | 87.9% | 56.8% | 92.0% | — | — | 70.3% |
| P7 | 87.9% | 56.8% | 92.0% | — | — | 64.8% |
| P8 | 87.9% | 56.8% | 92.0% | — | — | 68.3% |
| P9 | 87.2% | 68.8% | 96.0% | — | — | 90.5% |

P1 EM is 0.530 at $0.8424 per 1k queries. The cheapest pipeline within 2 EM points is P2, saving 78.8% against P1.

P5 (Jev decisions) EM 0.320 at $1136.38/1k; P9 (same stages, cheap LLM) EM 0.190 at $1377.17/1k. The gap is the model, not the decision stages.

P0 keeps 1412 context tokens, EM 0.510, $0.2467/1k. P3 keeps 692 tokens, EM 0.460, $0.3166/1k.

### Sensitivity ($/1k)

| scenario | P0 | P1 | P3 | P5 | P8 | P9 |
|---|---|---|---|---|---|---|
| Jev price ×1 | $0.2467 | $0.8424 | $0.3166 | $1136.38 | $1136.40 | $1377.17 |
| Jev price ×2 | $0.2467 | $0.8424 | $0.4566 | $1136.66 | $1136.68 | $1377.17 |
| Jev price ×5 | $0.2467 | $0.8424 | $0.8765 | $1137.47 | $1137.52 | $1377.17 |
| Jev price ×10 | $0.2467 | $0.8424 | $1.58 | $1138.82 | $1138.93 | $1377.17 |
| human handoff $0.5000 | $0.2467 | $0.8424 | $0.3166 | $284.38 | $284.40 | $345.17 |
| human handoff $2.00 | $0.2467 | $0.8424 | $0.3166 | $1136.38 | $1136.40 | $1377.17 |
| human handoff $5.00 | $0.2467 | $0.8424 | $0.3166 | $2840.38 | $2840.40 | $3441.17 |


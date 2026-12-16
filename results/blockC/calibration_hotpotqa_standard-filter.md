# Block C dev calibration — hotpotqa

50 answerable and 15 gold-removed dev questions. No test question is used. Generator for the grid: G-small.

## Rerank rule (mean of top-5 and top-8)

| rule | mean supporting recall | all supporting kept |
|---|---:|---:|
| relevance | 0.780 | 60.0% |
| max | 0.755 | 56.0% |
| mean | 0.755 | 56.0% |

## Top-k × filter (G-small, standard prompt)

| top-k | filter | EM | F1 | all supporting kept | ctx tokens |
|---:|---:|---:|---:|---:|---:|
| 5 | 0.2 | 0.380 | 0.551 | 40.0% | 298 |
| 5 | 0.3 | 0.380 | 0.542 | 36.0% | 244 |
| 5 | 0.4 | 0.360 | 0.521 | 26.0% | 193 |
| 5 | 0.5 | 0.380 | 0.555 | 18.0% | 172 |
| 8 | 0.2 | 0.480 | 0.676 | 68.0% | 486 |
| 8 | 0.3 | 0.520 | 0.703 | 60.0% | 371 |
| 8 | 0.4 | 0.480 | 0.682 | 48.0% | 292 |
| 8 | 0.5 | 0.480 | 0.682 | 38.0% | 246 |
| 10 | 0.2 | 0.580 | 0.747 | 90.0% | 556 |
| 10 | 0.3 | 0.560 | 0.748 | 80.0% | 405 |
| 10 | 0.4 | 0.540 | 0.726 | 66.0% | 320 |
| 10 | 0.5 | 0.540 | 0.721 | 52.0% | 266 |

## Abstention threshold (Youden J = true abstention − false abstention)

| threshold | true abstention | false abstention | J |
|---:|---:|---:|---:|
| 0.1 | 73.3% | 0.0% | 0.733 |
| 0.15 | 80.0% | 0.0% | 0.800 |
| 0.2 | 86.7% | 0.0% | 0.867 |
| 0.25 | 93.3% | 0.0% | 0.933 |
| 0.3 | 93.3% | 0.0% | 0.933 |
| 0.35 | 93.3% | 2.0% | 0.913 |
| 0.4 | 93.3% | 4.0% | 0.893 |
| 0.45 | 93.3% | 4.0% | 0.893 |
| 0.5 | 93.3% | 4.0% | 0.893 |
| 0.55 | 93.3% | 6.0% | 0.873 |
| 0.6 | 93.3% | 10.0% | 0.833 |
| 0.65 | 93.3% | 12.0% | 0.813 |
| 0.7 | 100.0% | 16.0% | 0.840 |

## Routing (G-small EM 0.560, G-large EM 0.680)

| question | threshold | EM | share to large |
|---|---:|---:|---:|
| tier | 0.00 | 0.680 | 100.0% |
| tier | 0.10 | 0.540 | 12.0% |
| tier | 0.20 | 0.540 | 6.0% |
| tier | 0.30 | 0.540 | 4.0% |
| tier | 0.40 | 0.560 | 0.0% |
| tier | 0.50 | 0.560 | 0.0% |
| tier | 0.60 | 0.560 | 0.0% |
| tier | 0.70 | 0.560 | 0.0% |
| tier | 0.80 | 0.560 | 0.0% |
| tier | 0.90 | 0.560 | 0.0% |
| tier | 1.00 | 0.560 | 0.0% |
| multi_hop | 0.00 | 0.680 | 100.0% |
| multi_hop | 0.10 | 0.680 | 90.0% |
| multi_hop | 0.20 | 0.660 | 84.0% |
| multi_hop | 0.30 | 0.660 | 76.0% |
| multi_hop | 0.40 | 0.660 | 70.0% |
| multi_hop | 0.50 | 0.640 | 62.0% |
| multi_hop | 0.60 | 0.640 | 58.0% |
| multi_hop | 0.70 | 0.620 | 54.0% |
| multi_hop | 0.80 | 0.600 | 42.0% |
| multi_hop | 0.90 | 0.580 | 22.0% |
| multi_hop | 1.00 | 0.560 | 0.0% |

**Chosen:** rule relevance, top-10, filter 0.3, abstain below 0.25, route `multi_hop` at P(large) ≥ 0.40.

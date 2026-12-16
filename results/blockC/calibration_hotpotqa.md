# Block C dev calibration — hotpotqa

50 answerable and 15 gold-removed dev questions. No test question is used. Generator for the grid: G-small.

## Rerank rule (mean of top-5 and top-8)

| rule | mean supporting recall | all supporting kept |
|---|---:|---:|
| relevance | 0.780 | 60.0% |
| max | 0.755 | 56.0% |
| mean | 0.755 | 56.0% |

## Filter prompt × top-k × filter (G-small)

| prompt | top-k | filter | EM | F1 | all supporting kept | ctx tokens |
|---|---:|---:|---:|---:|---:|---:|
| standard | 5 | 0.2 | 0.380 | 0.551 | 40.0% | 298 |
| standard | 5 | 0.3 | 0.380 | 0.542 | 36.0% | 244 |
| standard | 5 | 0.4 | 0.360 | 0.521 | 26.0% | 193 |
| standard | 5 | 0.5 | 0.380 | 0.555 | 18.0% | 172 |
| standard | 8 | 0.2 | 0.480 | 0.676 | 68.0% | 486 |
| standard | 8 | 0.3 | 0.520 | 0.703 | 60.0% | 371 |
| standard | 8 | 0.4 | 0.480 | 0.682 | 48.0% | 292 |
| standard | 8 | 0.5 | 0.480 | 0.682 | 38.0% | 246 |
| standard | 10 | 0.2 | 0.580 | 0.747 | 90.0% | 556 |
| standard | 10 | 0.3 | 0.560 | 0.748 | 80.0% | 405 |
| standard | 10 | 0.4 | 0.540 | 0.726 | 66.0% | 320 |
| standard | 10 | 0.5 | 0.540 | 0.721 | 52.0% | 266 |
| bridge | 5 | 0.2 | 0.360 | 0.536 | 44.0% | 630 |
| bridge | 5 | 0.3 | 0.380 | 0.552 | 44.0% | 578 |
| bridge | 5 | 0.4 | 0.380 | 0.556 | 44.0% | 509 |
| bridge | 5 | 0.5 | 0.360 | 0.552 | 44.0% | 439 |
| bridge | 8 | 0.2 | 0.460 | 0.615 | 76.0% | 1071 |
| bridge | 8 | 0.3 | 0.480 | 0.657 | 76.0% | 967 |
| bridge | 8 | 0.4 | 0.500 | 0.645 | 74.0% | 825 |
| bridge | 8 | 0.5 | 0.500 | 0.657 | 74.0% | 737 |
| bridge | 10 | 0.2 | 0.520 | 0.691 | 100.0% | 1324 |
| bridge | 10 | 0.3 | 0.560 | 0.717 | 100.0% | 1168 |
| bridge | 10 | 0.4 | 0.600 | 0.737 | 98.0% | 988 |
| bridge | 10 | 0.5 | 0.600 | 0.751 | 98.0% | 869 |

## Abstention threshold (Youden J = true abstention − false abstention)

| threshold | true abstention | false abstention | J |
|---:|---:|---:|---:|
| 0.1 | 66.7% | 0.0% | 0.667 |
| 0.15 | 73.3% | 0.0% | 0.733 |
| 0.2 | 80.0% | 0.0% | 0.800 |
| 0.25 | 86.7% | 0.0% | 0.867 |
| 0.3 | 93.3% | 0.0% | 0.933 |
| 0.35 | 93.3% | 0.0% | 0.933 |
| 0.4 | 93.3% | 0.0% | 0.933 |
| 0.45 | 93.3% | 0.0% | 0.933 |
| 0.5 | 93.3% | 2.0% | 0.913 |
| 0.55 | 93.3% | 4.0% | 0.893 |
| 0.6 | 93.3% | 6.0% | 0.873 |
| 0.65 | 100.0% | 6.0% | 0.940 |
| 0.7 | 100.0% | 8.0% | 0.920 |

## Routing (G-small EM 0.600, G-large EM 0.680)

| question | threshold | EM | share to large |
|---|---:|---:|---:|
| tier | 0.00 | 0.680 | 100.0% |
| tier | 0.10 | 0.580 | 12.0% |
| tier | 0.20 | 0.580 | 6.0% |
| tier | 0.30 | 0.600 | 2.0% |
| tier | 0.40 | 0.600 | 2.0% |
| tier | 0.50 | 0.600 | 0.0% |
| tier | 0.60 | 0.600 | 0.0% |
| tier | 0.70 | 0.600 | 0.0% |
| tier | 0.80 | 0.600 | 0.0% |
| tier | 0.90 | 0.600 | 0.0% |
| tier | 1.00 | 0.600 | 0.0% |
| multi_hop | 0.00 | 0.680 | 100.0% |
| multi_hop | 0.10 | 0.640 | 90.0% |
| multi_hop | 0.20 | 0.620 | 84.0% |
| multi_hop | 0.30 | 0.620 | 76.0% |
| multi_hop | 0.40 | 0.620 | 70.0% |
| multi_hop | 0.50 | 0.600 | 62.0% |
| multi_hop | 0.60 | 0.600 | 58.0% |
| multi_hop | 0.70 | 0.600 | 54.0% |
| multi_hop | 0.80 | 0.600 | 42.0% |
| multi_hop | 0.90 | 0.620 | 22.0% |
| multi_hop | 1.00 | 0.600 | 0.0% |

**Chosen:** rule relevance, top-10, filter 0.5 (bridge prompt), abstain below 0.65, route `multi_hop` at P(large) ≥ 0.05.

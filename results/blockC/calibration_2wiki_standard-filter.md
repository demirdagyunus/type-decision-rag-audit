# Block C dev calibration — 2wiki

50 answerable and 15 gold-removed dev questions. No test question is used. Generator for the grid: G-small.

## Rerank rule (mean of top-5 and top-8)

| rule | mean supporting recall | all supporting kept |
|---|---:|---:|
| relevance | 0.843 | 66.0% |
| max | 0.807 | 61.0% |
| mean | 0.825 | 63.0% |

## Top-k × filter (G-small, standard prompt)

| top-k | filter | EM | F1 | all supporting kept | ctx tokens |
|---:|---:|---:|---:|---:|---:|
| 5 | 0.2 | 0.240 | 0.460 | 46.0% | 259 |
| 5 | 0.3 | 0.220 | 0.395 | 40.0% | 207 |
| 5 | 0.4 | 0.240 | 0.398 | 32.0% | 168 |
| 5 | 0.5 | 0.220 | 0.348 | 30.0% | 140 |
| 8 | 0.2 | 0.360 | 0.554 | 68.0% | 350 |
| 8 | 0.3 | 0.300 | 0.474 | 50.0% | 267 |
| 8 | 0.4 | 0.300 | 0.452 | 40.0% | 204 |
| 8 | 0.5 | 0.300 | 0.424 | 36.0% | 167 |
| 10 | 0.2 | 0.380 | 0.574 | 82.0% | 378 |
| 10 | 0.3 | 0.340 | 0.509 | 60.0% | 291 |
| 10 | 0.4 | 0.360 | 0.507 | 44.0% | 220 |
| 10 | 0.5 | 0.340 | 0.457 | 40.0% | 180 |

## Abstention threshold (Youden J = true abstention − false abstention)

| threshold | true abstention | false abstention | J |
|---:|---:|---:|---:|
| 0.1 | 80.0% | 6.0% | 0.740 |
| 0.15 | 93.3% | 12.0% | 0.813 |
| 0.2 | 93.3% | 14.0% | 0.793 |
| 0.25 | 93.3% | 18.0% | 0.753 |
| 0.3 | 100.0% | 18.0% | 0.820 |
| 0.35 | 100.0% | 20.0% | 0.800 |
| 0.4 | 100.0% | 24.0% | 0.760 |
| 0.45 | 100.0% | 26.0% | 0.740 |
| 0.5 | 100.0% | 28.0% | 0.720 |
| 0.55 | 100.0% | 28.0% | 0.720 |
| 0.6 | 100.0% | 28.0% | 0.720 |
| 0.65 | 100.0% | 32.0% | 0.680 |
| 0.7 | 100.0% | 32.0% | 0.680 |

## Routing (G-small EM 0.380, G-large EM 0.600)

| question | threshold | EM | share to large |
|---|---:|---:|---:|
| tier | 0.00 | 0.600 | 100.0% |
| tier | 0.10 | 0.400 | 40.0% |
| tier | 0.20 | 0.380 | 30.0% |
| tier | 0.30 | 0.380 | 24.0% |
| tier | 0.40 | 0.380 | 20.0% |
| tier | 0.50 | 0.400 | 10.0% |
| tier | 0.60 | 0.380 | 6.0% |
| tier | 0.70 | 0.380 | 6.0% |
| tier | 0.80 | 0.380 | 0.0% |
| tier | 0.90 | 0.380 | 0.0% |
| tier | 1.00 | 0.380 | 0.0% |
| multi_hop | 0.00 | 0.600 | 100.0% |
| multi_hop | 0.10 | 0.600 | 100.0% |
| multi_hop | 0.20 | 0.600 | 100.0% |
| multi_hop | 0.30 | 0.600 | 98.0% |
| multi_hop | 0.40 | 0.600 | 96.0% |
| multi_hop | 0.50 | 0.580 | 90.0% |
| multi_hop | 0.60 | 0.580 | 84.0% |
| multi_hop | 0.70 | 0.580 | 72.0% |
| multi_hop | 0.80 | 0.580 | 60.0% |
| multi_hop | 0.90 | 0.460 | 38.0% |
| multi_hop | 1.00 | 0.380 | 0.0% |

**Chosen:** rule relevance, top-10, filter 0.2, abstain below 0.3, route `multi_hop` at P(large) ≥ 0.80.

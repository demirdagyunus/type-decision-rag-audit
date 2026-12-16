# Block C dev calibration — 2wiki

50 answerable and 15 gold-removed dev questions. No test question is used. Generator for the grid: G-small.

## Rerank rule (mean of top-5 and top-8)

| rule | mean supporting recall | all supporting kept |
|---|---:|---:|
| relevance | 0.843 | 66.0% |
| max | 0.807 | 61.0% |
| mean | 0.825 | 63.0% |

## Filter prompt × top-k × filter (G-small)

| prompt | top-k | filter | EM | F1 | all supporting kept | ctx tokens |
|---|---:|---:|---:|---:|---:|---:|
| standard | 5 | 0.2 | 0.240 | 0.460 | 46.0% | 259 |
| standard | 5 | 0.3 | 0.220 | 0.395 | 40.0% | 207 |
| standard | 5 | 0.4 | 0.240 | 0.398 | 32.0% | 168 |
| standard | 5 | 0.5 | 0.220 | 0.348 | 30.0% | 140 |
| standard | 8 | 0.2 | 0.360 | 0.554 | 68.0% | 350 |
| standard | 8 | 0.3 | 0.300 | 0.474 | 50.0% | 267 |
| standard | 8 | 0.4 | 0.300 | 0.452 | 40.0% | 204 |
| standard | 8 | 0.5 | 0.300 | 0.424 | 36.0% | 167 |
| standard | 10 | 0.2 | 0.380 | 0.574 | 82.0% | 378 |
| standard | 10 | 0.3 | 0.340 | 0.509 | 60.0% | 293 |
| standard | 10 | 0.4 | 0.360 | 0.507 | 44.0% | 220 |
| standard | 10 | 0.5 | 0.340 | 0.457 | 40.0% | 180 |
| bridge | 5 | 0.2 | 0.160 | 0.354 | 54.0% | 414 |
| bridge | 5 | 0.3 | 0.160 | 0.367 | 52.0% | 368 |
| bridge | 5 | 0.4 | 0.180 | 0.375 | 50.0% | 346 |
| bridge | 5 | 0.5 | 0.240 | 0.409 | 46.0% | 310 |
| bridge | 8 | 0.2 | 0.340 | 0.460 | 78.0% | 598 |
| bridge | 8 | 0.3 | 0.340 | 0.505 | 76.0% | 513 |
| bridge | 8 | 0.4 | 0.360 | 0.534 | 74.0% | 476 |
| bridge | 8 | 0.5 | 0.400 | 0.547 | 70.0% | 423 |
| bridge | 10 | 0.2 | 0.340 | 0.474 | 100.0% | 704 |
| bridge | 10 | 0.3 | 0.360 | 0.539 | 98.0% | 603 |
| bridge | 10 | 0.4 | 0.380 | 0.569 | 96.0% | 552 |
| bridge | 10 | 0.5 | 0.440 | 0.587 | 92.0% | 479 |

## Abstention threshold (Youden J = true abstention − false abstention)

| threshold | true abstention | false abstention | J |
|---:|---:|---:|---:|
| 0.1 | 80.0% | 6.0% | 0.740 |
| 0.15 | 93.3% | 10.0% | 0.833 |
| 0.2 | 93.3% | 12.0% | 0.813 |
| 0.25 | 93.3% | 12.0% | 0.813 |
| 0.3 | 100.0% | 12.0% | 0.880 |
| 0.35 | 100.0% | 14.0% | 0.860 |
| 0.4 | 100.0% | 14.0% | 0.860 |
| 0.45 | 100.0% | 18.0% | 0.820 |
| 0.5 | 100.0% | 18.0% | 0.820 |
| 0.55 | 100.0% | 18.0% | 0.820 |
| 0.6 | 100.0% | 18.0% | 0.820 |
| 0.65 | 100.0% | 18.0% | 0.820 |
| 0.7 | 100.0% | 18.0% | 0.820 |

## Routing (G-small EM 0.440, G-large EM 0.620)

| question | threshold | EM | share to large |
|---|---:|---:|---:|
| tier | 0.00 | 0.620 | 100.0% |
| tier | 0.10 | 0.420 | 36.0% |
| tier | 0.20 | 0.420 | 22.0% |
| tier | 0.30 | 0.400 | 18.0% |
| tier | 0.40 | 0.420 | 12.0% |
| tier | 0.50 | 0.420 | 12.0% |
| tier | 0.60 | 0.440 | 8.0% |
| tier | 0.70 | 0.440 | 4.0% |
| tier | 0.80 | 0.440 | 0.0% |
| tier | 0.90 | 0.440 | 0.0% |
| tier | 1.00 | 0.440 | 0.0% |
| multi_hop | 0.00 | 0.620 | 100.0% |
| multi_hop | 0.10 | 0.620 | 100.0% |
| multi_hop | 0.20 | 0.620 | 100.0% |
| multi_hop | 0.30 | 0.600 | 98.0% |
| multi_hop | 0.40 | 0.600 | 96.0% |
| multi_hop | 0.50 | 0.580 | 90.0% |
| multi_hop | 0.60 | 0.580 | 84.0% |
| multi_hop | 0.70 | 0.560 | 72.0% |
| multi_hop | 0.80 | 0.580 | 60.0% |
| multi_hop | 0.90 | 0.480 | 38.0% |
| multi_hop | 1.00 | 0.440 | 0.0% |

**Chosen:** rule relevance, top-10, filter 0.5 (bridge prompt), abstain below 0.3, route `multi_hop` at P(large) ≥ 0.45.

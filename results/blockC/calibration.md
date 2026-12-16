# Block C — dev calibration

40 answerable HotpotQA questions from the A2 dev split; the Block C test questions are not used. Context size is top-8.

## Rerank combine rule

| rule | mean supporting recall | all supporting passages kept |
|---|---:|---:|
| relevance | 0.887 | 77.5% |
| max | 0.850 | 70.0% |
| mean | 0.863 | 72.5% |

Chosen: **relevance**.

## Routing threshold on P(large)

G-small EM 0.500, G-large EM 0.600. A point qualifies when its EM is within 0.02 of all-large; the qualifying point with the smallest large share wins.

| question | threshold | EM | share to large |
|---|---:|---:|---:|
| tier | 0.00 | 0.600 | 100.0% |
| tier | 0.10 | 0.500 | 20.0% |
| tier | 0.15 | 0.500 | 15.0% |
| tier | 0.20 | 0.500 | 15.0% |
| tier | 0.25 | 0.500 | 15.0% |
| tier | 0.30 | 0.500 | 12.5% |
| tier | 0.35 | 0.500 | 10.0% |
| tier | 0.40 | 0.500 | 7.5% |
| tier | 0.45 | 0.500 | 7.5% |
| tier | 0.50 | 0.500 | 7.5% |
| tier | 0.55 | 0.500 | 5.0% |
| tier | 0.60 | 0.500 | 5.0% |
| tier | 1.00 | 0.500 | 0.0% |
| multi_hop | 0.00 | 0.600 | 100.0% |
| multi_hop | 0.10 | 0.600 | 95.0% |
| multi_hop | 0.15 | 0.600 | 90.0% |
| multi_hop | 0.20 | 0.575 | 87.5% |
| multi_hop | 0.25 | 0.575 | 82.5% |
| multi_hop | 0.30 | 0.575 | 80.0% |
| multi_hop | 0.35 | 0.575 | 80.0% |
| multi_hop | 0.40 | 0.575 | 75.0% |
| multi_hop | 0.45 | 0.575 | 75.0% |
| multi_hop | 0.50 | 0.575 | 70.0% |
| multi_hop | 0.55 | 0.575 | 67.5% |
| multi_hop | 0.60 | 0.575 | 65.0% |
| multi_hop | 1.00 | 0.500 | 0.0% |

Chosen: **multi_hop** at P(large) ≥ 0.15 (EM 0.600, 90.0% to large).

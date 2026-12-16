# Abstention v2 — new thresholds, AURC and coverage–risk (roadmap 1.3)

Loss: 1 − EM on answerable questions; on gold-removed questions 0 when the generator answers `unknown`, else 1 (`generator` loss). `handoff` loss counts every gold-removed question that is not handed off as an error; `answerable` uses answerable questions only. Confidence: Jev P(sufficient) on the P5 context; answers: P4 on the same context. E-AURC = AURC − oracle AURC (lower is better); random = full-coverage risk − oracle. 95% CIs resample base questions (an answerable item and its gold-removed copy move together).

## Threshold-free

| test set / generator / loss | n | risk @100% | AURC Jev | E-AURC Jev [95% CI] | E-AURC passage count [95% CI] | E-AURC random |
|---|---:|---:|---:|---|---|---:|
| original/small/generator | 125 | 0.392 | 0.361 | 0.270 [0.196, 0.362] | 0.333 [0.250, 0.408] | 0.301 |
| original/small/handoff | 125 | 0.544 | 0.381 | 0.193 [0.125, 0.273] | 0.288 [0.204, 0.365] | 0.356 |
| original/small/answerable | 100 | 0.430 | 0.350 | 0.238 [0.157, 0.335] | 0.290 [0.193, 0.385] | 0.318 |
| original/large/generator | 125 | 0.376 | 0.271 | 0.188 [0.117, 0.271] | 0.261 [0.188, 0.336] | 0.293 |
| original/large/handoff | 125 | 0.488 | 0.287 | 0.139 [0.078, 0.215] | 0.231 [0.156, 0.312] | 0.341 |
| original/large/answerable | 100 | 0.360 | 0.248 | 0.172 [0.095, 0.267] | 0.209 [0.126, 0.305] | 0.284 |
| hotpotqa/small/generator | 375 | 0.421 | 0.431 | 0.325 [0.275, 0.372] | 0.348 [0.295, 0.400] | 0.316 |
| hotpotqa/small/handoff | 375 | 0.568 | 0.445 | 0.239 [0.197, 0.280] | 0.302 [0.253, 0.345] | 0.362 |
| hotpotqa/small/answerable | 300 | 0.460 | 0.419 | 0.291 [0.239, 0.341] | 0.335 [0.279, 0.389] | 0.332 |
| hotpotqa/large/generator | 375 | 0.357 | 0.331 | 0.258 [0.211, 0.309] | 0.277 [0.228, 0.325] | 0.284 |
| hotpotqa/large/handoff | 375 | 0.485 | 0.344 | 0.200 [0.158, 0.245] | 0.257 [0.211, 0.304] | 0.341 |
| hotpotqa/large/answerable | 300 | 0.357 | 0.314 | 0.241 [0.190, 0.295] | 0.272 [0.216, 0.326] | 0.283 |
| 2wiki/small/generator | 375 | 0.541 | 0.619 | 0.435 [0.385, 0.482] | 0.410 [0.360, 0.455] | 0.357 |
| 2wiki/small/handoff | 375 | 0.701 | 0.637 | 0.296 [0.252, 0.336] | 0.294 [0.247, 0.332] | 0.360 |
| 2wiki/small/answerable | 300 | 0.627 | 0.627 | 0.368 [0.314, 0.417] | 0.349 [0.294, 0.395] | 0.367 |
| 2wiki/large/generator | 375 | 0.419 | 0.290 | 0.186 [0.151, 0.224] | 0.312 [0.262, 0.366] | 0.315 |
| 2wiki/large/handoff | 375 | 0.568 | 0.310 | 0.103 [0.076, 0.136] | 0.249 [0.208, 0.299] | 0.362 |
| 2wiki/large/answerable | 300 | 0.460 | 0.256 | 0.128 [0.093, 0.167] | 0.285 [0.236, 0.344] | 0.332 |

## Rerun with the dev-chosen thresholds

### original: abstain below 0.4 (old) → 0.07 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.640 | 0.755 | 0.0% | 0.0% | 1.627 | 1.73 |
| P4 | small | old | 0.570 | 0.711 | 0.0% | 0.0% | 0.356 | 0.46 |
| P5 | large | old | 0.620 | 0.718 | 12.0% | 88.0% | 1.364 | 545.46 |
| P5 | small | old | 0.540 | 0.663 | 12.0% | 88.0% | 0.378 | 544.48 |
| P6 | routed | old | 0.620 | 0.712 | 12.0% | 88.0% | 1.327 | 545.43 |
| P5 | large | new | 0.640 | 0.755 | 4.0% | 56.0% | 1.570 | 289.67 |
| P5 | small | new | 0.570 | 0.711 | 4.0% | 56.0% | 0.384 | 288.48 |
| P6 | routed | new | 0.650 | 0.752 | 4.0% | 56.0% | 1.526 | 289.63 |

### hotpotqa: abstain below 0.65 (old) → 0.25 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.643 | 0.796 | 0.0% | 0.0% | 2.930 | 3.03 |
| P4 | small | old | 0.540 | 0.717 | 0.0% | 0.0% | 0.487 | 0.59 |
| P5 | large | old | 0.553 | 0.693 | 16.0% | 90.7% | 2.312 | 621.08 |
| P5 | small | old | 0.467 | 0.626 | 16.0% | 90.7% | 0.515 | 619.28 |
| P6 | routed | old | 0.557 | 0.697 | 16.0% | 90.7% | 2.205 | 620.97 |
| P5 | large | new | 0.617 | 0.769 | 5.3% | 80.0% | 2.623 | 408.06 |
| P5 | small | new | 0.513 | 0.690 | 5.3% | 80.0% | 0.526 | 405.96 |
| P6 | routed | new | 0.620 | 0.773 | 5.3% | 80.0% | 2.474 | 407.91 |

### 2wiki: abstain below 0.3 (old) → 0.11 (new)

| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P4 | large | old | 0.540 | 0.647 | 0.0% | 0.0% | 2.377 | 2.48 |
| P4 | small | old | 0.373 | 0.531 | 0.0% | 0.0% | 0.427 | 0.53 |
| P5 | large | old | 0.530 | 0.630 | 15.7% | 90.7% | 2.049 | 615.48 |
| P5 | small | old | 0.333 | 0.484 | 15.7% | 90.7% | 0.457 | 613.89 |
| P6 | routed | old | 0.510 | 0.613 | 15.7% | 90.7% | 1.788 | 615.22 |
| P5 | large | new | 0.540 | 0.646 | 6.0% | 77.3% | 2.244 | 407.68 |
| P5 | small | new | 0.367 | 0.524 | 6.0% | 77.3% | 0.463 | 405.90 |
| P6 | routed | new | 0.520 | 0.628 | 6.0% | 77.3% | 1.919 | 407.35 |


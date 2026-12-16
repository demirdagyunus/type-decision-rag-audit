# Evidence-loss experiment — 2wiki

300 answerable test questions with G-small in every condition; the first 200 also with G-large in the listed conditions. Same Jev scores everywhere: rerank by relevance, filter by P(needed) under the standard or bridge-aware prompt. `+gold` adds back the supporting passages the condition dropped. Abstention is Jev's P(sufficient) below 0.3 (the dev-chosen threshold) and is reported, not applied, so EM is always the generator's answer.

## Conditions

| generator | condition | n | EM | F1 | all gold kept | gold recall | ctx tokens | would abstain |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| large | k10-fnone | 200 | 0.595 | 0.698 | 100.0% | 1.000 | 946 | 6.5% |
| large | k5-f0.5-standard | 200 | 0.150 | 0.190 | 16.5% | 0.384 | 137 | 62.0% |
| large | k5-fnone | 200 | 0.275 | 0.347 | 43.0% | 0.689 | 500 | 49.0% |
| large | k8-f0.3-bridge | 200 | 0.540 | 0.622 | 81.0% | 0.920 | 642 | 18.5% |
| large | k8-f0.3-standard | 200 | 0.330 | 0.402 | 46.0% | 0.720 | 335 | 34.0% |
| large | k5-f0.5-standard+gold | 200 | 0.625 | 0.725 | 100.0% | 1.000 | 385 | 8.5% |
| large | k5-fnone+gold | 200 | 0.595 | 0.708 | 100.0% | 1.000 | 624 | 7.0% |
| large | k8-f0.3-bridge+gold | 200 | 0.610 | 0.706 | 100.0% | 1.000 | 671 | 7.5% |
| large | k8-f0.3-standard+gold | 200 | 0.615 | 0.713 | 100.0% | 1.000 | 451 | 8.5% |
| small | k10-f0.3-bridge | 300 | 0.343 | 0.496 | 98.7% | 0.994 | 744 | 11.3% |
| small | k10-f0.3-standard | 300 | 0.353 | 0.486 | 55.3% | 0.765 | 374 | 28.0% |
| small | k10-f0.5-bridge | 300 | 0.373 | 0.531 | 92.0% | 0.967 | 605 | 15.7% |
| small | k10-f0.5-standard | 300 | 0.243 | 0.347 | 32.3% | 0.530 | 218 | 44.7% |
| small | k10-fnone | 300 | 0.307 | 0.447 | 100.0% | 1.000 | 936 | 8.7% |
| small | k5-f0.3-bridge | 300 | 0.263 | 0.350 | 42.3% | 0.688 | 417 | 51.3% |
| small | k5-f0.3-standard | 300 | 0.273 | 0.347 | 24.7% | 0.529 | 233 | 56.3% |
| small | k5-f0.5-bridge | 300 | 0.280 | 0.370 | 39.3% | 0.669 | 357 | 52.7% |
| small | k5-f0.5-standard | 300 | 0.173 | 0.234 | 16.0% | 0.373 | 137 | 63.7% |
| small | k5-fnone | 300 | 0.223 | 0.310 | 43.0% | 0.693 | 493 | 52.3% |
| small | k8-f0.3-bridge | 300 | 0.320 | 0.453 | 80.7% | 0.917 | 638 | 20.3% |
| small | k8-f0.3-standard | 300 | 0.350 | 0.467 | 45.0% | 0.709 | 335 | 34.0% |
| small | k8-f0.5-bridge | 300 | 0.360 | 0.500 | 75.0% | 0.891 | 532 | 25.0% |
| small | k8-f0.5-standard | 300 | 0.223 | 0.319 | 27.7% | 0.496 | 201 | 48.7% |
| small | k8-fnone | 300 | 0.283 | 0.415 | 82.0% | 0.923 | 773 | 20.7% |
| small | k10-f0.3-bridge+gold | 300 | 0.343 | 0.496 | 100.0% | 1.000 | 745 | 11.0% |
| small | k10-f0.3-standard+gold | 300 | 0.447 | 0.599 | 100.0% | 1.000 | 466 | 10.7% |
| small | k10-f0.5-bridge+gold | 300 | 0.373 | 0.532 | 100.0% | 1.000 | 620 | 10.3% |
| small | k10-f0.5-standard+gold | 300 | 0.470 | 0.620 | 100.0% | 1.000 | 406 | 9.7% |
| small | k5-f0.3-bridge+gold | 300 | 0.400 | 0.547 | 100.0% | 1.000 | 542 | 10.0% |
| small | k5-f0.3-standard+gold | 300 | 0.487 | 0.631 | 100.0% | 1.000 | 420 | 10.7% |
| small | k5-f0.5-bridge+gold | 300 | 0.423 | 0.579 | 100.0% | 1.000 | 489 | 9.3% |
| small | k5-f0.5-standard+gold | 300 | 0.493 | 0.635 | 100.0% | 1.000 | 385 | 10.0% |
| small | k5-fnone+gold | 300 | 0.337 | 0.474 | 100.0% | 1.000 | 617 | 9.7% |
| small | k8-f0.3-bridge+gold | 300 | 0.347 | 0.497 | 100.0% | 1.000 | 668 | 9.0% |
| small | k8-f0.3-standard+gold | 300 | 0.463 | 0.613 | 100.0% | 1.000 | 449 | 10.3% |
| small | k8-f0.5-bridge+gold | 300 | 0.390 | 0.548 | 100.0% | 1.000 | 575 | 10.3% |
| small | k8-f0.5-standard+gold | 300 | 0.483 | 0.633 | 100.0% | 1.000 | 403 | 9.7% |
| small | k8-fnone+gold | 300 | 0.303 | 0.448 | 100.0% | 1.000 | 802 | 9.7% |

## Gold reinsertion

`lost` is the number of questions where the condition dropped at least one supporting passage. The paired Δ and its 95% bootstrap CI are on those questions. `explained` is the share of the EM gap to full context (k10, no filter) that reinsertion closes over all questions.

| generator | condition | lost | EM lost→+gold | Δ (95% CI) | EM full / cond / +gold | explained | abstain on lost →+gold |
|---|---|---:|---|---|---|---:|---|
| small | k5-fnone | 171 | 0.170→0.368 | +0.199 (+0.129, +0.269) | 0.307 / 0.223 / 0.337 | 136% | 84%→9% |
| small | k5-f0.3-standard | 226 | 0.186→0.469 | +0.283 (+0.217, +0.354) | 0.307 / 0.273 / 0.487 | 640% | 73%→13% |
| small | k5-f0.3-bridge | 173 | 0.185→0.422 | +0.237 (+0.173, +0.306) | 0.307 / 0.263 / 0.400 | 315% | 82%→10% |
| small | k5-f0.5-standard | 252 | 0.095→0.476 | +0.381 (+0.321, +0.444) | 0.307 / 0.173 / 0.493 | 240% | 75%→12% |
| small | k5-f0.5-bridge | 182 | 0.176→0.412 | +0.236 (+0.165, +0.313) | 0.307 / 0.280 / 0.423 | 538% | 80%→9% |
| small | k8-fnone | 54 | 0.259→0.370 | +0.111 (+0.000, +0.223) | 0.307 / 0.283 / 0.303 | 86% | 69%→7% |
| small | k8-f0.3-standard | 165 | 0.261→0.467 | +0.206 (+0.139, +0.279) | 0.307 / 0.350 / 0.463 | — | 60%→17% |
| small | k8-f0.3-bridge | 58 | 0.276→0.414 | +0.138 (+0.017, +0.259) | 0.307 / 0.320 / 0.347 | — | 69%→10% |
| small | k8-f0.5-standard | 217 | 0.111→0.470 | +0.359 (+0.295, +0.429) | 0.307 / 0.223 / 0.483 | 312% | 66%→12% |
| small | k8-f0.5-bridge | 75 | 0.307→0.427 | +0.120 (+0.027, +0.213) | 0.307 / 0.360 / 0.390 | — | 68%→9% |
| small | k10-f0.3-standard | 134 | 0.284→0.493 | +0.209 (+0.134, +0.291) | 0.307 / 0.353 / 0.447 | — | 59%→20% |
| small | k10-f0.3-bridge | 4 | 0.250→0.250 | +0.000 (+0.000, +0.000) | 0.307 / 0.343 / 0.343 | — | 75%→50% |
| small | k10-f0.5-standard | 203 | 0.123→0.458 | +0.335 (+0.271, +0.394) | 0.307 / 0.243 / 0.470 | 358% | 65%→13% |
| small | k10-f0.5-bridge | 24 | 0.417→0.417 | +0.000 (-0.125, +0.125) | 0.307 / 0.373 / 0.373 | — | 75%→8% |
| large | k5-fnone | 114 | 0.053→0.614 | +0.561 (+0.465, +0.649) | 0.595 / 0.275 / 0.595 | 100% | 82%→8% |
| large | k5-f0.5-standard | 167 | 0.048→0.617 | +0.569 (+0.491, +0.647) | 0.595 / 0.150 / 0.625 | 107% | 74%→10% |
| large | k8-f0.3-standard | 108 | 0.046→0.574 | +0.528 (+0.426, +0.630) | 0.595 / 0.330 / 0.615 | 108% | 62%→15% |
| large | k8-f0.3-bridge | 38 | 0.211→0.579 | +0.368 (+0.211, +0.526) | 0.595 / 0.540 / 0.610 | 127% | 68%→11% |

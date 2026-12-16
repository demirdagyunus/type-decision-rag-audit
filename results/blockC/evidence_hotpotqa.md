# Evidence-loss experiment — hotpotqa

300 answerable test questions with G-small in every condition; the first 200 also with G-large in the listed conditions. Same Jev scores everywhere: rerank by relevance, filter by P(needed) under the standard or bridge-aware prompt. `+gold` adds back the supporting passages the condition dropped. Abstention is Jev's P(sufficient) below 0.65 (the dev-chosen threshold) and is reported, not applied, so EM is always the generator's answer.

## Conditions

| generator | condition | n | EM | F1 | all gold kept | gold recall | ctx tokens | would abstain |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| large | k10-fnone | 200 | 0.595 | 0.766 | 100.0% | 1.000 | 1432 | 14.5% |
| large | k5-f0.5-standard | 200 | 0.340 | 0.472 | 24.0% | 0.520 | 190 | 53.0% |
| large | k5-fnone | 200 | 0.430 | 0.595 | 48.5% | 0.688 | 703 | 40.0% |
| large | k8-f0.3-bridge | 200 | 0.535 | 0.705 | 79.0% | 0.890 | 893 | 23.5% |
| large | k8-f0.3-standard | 200 | 0.505 | 0.649 | 58.5% | 0.775 | 364 | 28.5% |
| large | k5-f0.5-standard+gold | 200 | 0.620 | 0.784 | 100.0% | 1.000 | 298 | 15.0% |
| large | k5-fnone+gold | 200 | 0.605 | 0.776 | 100.0% | 1.000 | 773 | 16.0% |
| large | k8-f0.3-bridge+gold | 200 | 0.615 | 0.790 | 100.0% | 1.000 | 917 | 16.0% |
| large | k8-f0.3-standard+gold | 200 | 0.615 | 0.783 | 100.0% | 1.000 | 414 | 15.0% |
| small | k10-f0.3-bridge | 300 | 0.513 | 0.689 | 99.0% | 0.995 | 1131 | 15.3% |
| small | k10-f0.3-standard | 300 | 0.500 | 0.679 | 74.0% | 0.863 | 408 | 19.3% |
| small | k10-f0.5-bridge | 300 | 0.540 | 0.717 | 96.0% | 0.980 | 811 | 16.0% |
| small | k10-f0.5-standard | 300 | 0.490 | 0.646 | 52.3% | 0.742 | 278 | 31.0% |
| small | k10-fnone | 300 | 0.503 | 0.677 | 100.0% | 1.000 | 1429 | 14.3% |
| small | k5-f0.3-bridge | 300 | 0.427 | 0.561 | 48.0% | 0.688 | 576 | 43.3% |
| small | k5-f0.3-standard | 300 | 0.390 | 0.536 | 35.7% | 0.600 | 245 | 46.0% |
| small | k5-f0.5-bridge | 300 | 0.423 | 0.571 | 47.0% | 0.682 | 428 | 42.7% |
| small | k5-f0.5-standard | 300 | 0.367 | 0.504 | 24.0% | 0.523 | 181 | 54.3% |
| small | k5-fnone | 300 | 0.400 | 0.539 | 48.7% | 0.692 | 702 | 42.7% |
| small | k8-f0.3-bridge | 300 | 0.480 | 0.640 | 79.7% | 0.895 | 912 | 24.0% |
| small | k8-f0.3-standard | 300 | 0.463 | 0.635 | 60.0% | 0.783 | 351 | 27.7% |
| small | k8-f0.5-bridge | 300 | 0.503 | 0.670 | 77.3% | 0.883 | 669 | 23.3% |
| small | k8-f0.5-standard | 300 | 0.457 | 0.604 | 41.7% | 0.672 | 243 | 38.3% |
| small | k8-fnone | 300 | 0.480 | 0.637 | 80.7% | 0.900 | 1134 | 23.3% |
| small | k10-f0.3-bridge+gold | 300 | 0.513 | 0.689 | 100.0% | 1.000 | 1132 | 15.0% |
| small | k10-f0.3-standard+gold | 300 | 0.530 | 0.720 | 100.0% | 1.000 | 440 | 15.0% |
| small | k10-f0.5-bridge+gold | 300 | 0.543 | 0.724 | 100.0% | 1.000 | 816 | 15.3% |
| small | k10-f0.5-standard+gold | 300 | 0.547 | 0.728 | 100.0% | 1.000 | 336 | 15.3% |
| small | k5-f0.3-bridge+gold | 300 | 0.533 | 0.701 | 100.0% | 1.000 | 644 | 15.7% |
| small | k5-f0.3-standard+gold | 300 | 0.527 | 0.717 | 100.0% | 1.000 | 334 | 14.0% |
| small | k5-f0.5-bridge+gold | 300 | 0.543 | 0.718 | 100.0% | 1.000 | 498 | 15.3% |
| small | k5-f0.5-standard+gold | 300 | 0.537 | 0.718 | 100.0% | 1.000 | 287 | 14.7% |
| small | k5-fnone+gold | 300 | 0.527 | 0.699 | 100.0% | 1.000 | 770 | 15.3% |
| small | k8-f0.3-bridge+gold | 300 | 0.527 | 0.690 | 100.0% | 1.000 | 935 | 15.7% |
| small | k8-f0.3-standard+gold | 300 | 0.530 | 0.715 | 100.0% | 1.000 | 400 | 14.7% |
| small | k8-f0.5-bridge+gold | 300 | 0.550 | 0.718 | 100.0% | 1.000 | 696 | 14.3% |
| small | k8-f0.5-standard+gold | 300 | 0.543 | 0.722 | 100.0% | 1.000 | 318 | 15.3% |
| small | k8-fnone+gold | 300 | 0.523 | 0.687 | 100.0% | 1.000 | 1156 | 14.3% |

## Gold reinsertion

`lost` is the number of questions where the condition dropped at least one supporting passage. The paired Δ and its 95% bootstrap CI are on those questions. `explained` is the share of the EM gap to full context (k10, no filter) that reinsertion closes over all questions.

| generator | condition | lost | EM lost→+gold | Δ (95% CI) | EM full / cond / +gold | explained | abstain on lost →+gold |
|---|---|---:|---|---|---|---:|---|
| small | k5-fnone | 154 | 0.286→0.532 | +0.247 (+0.182, +0.325) | 0.503 / 0.400 / 0.527 | 123% | 70%→17% |
| small | k5-f0.3-standard | 193 | 0.301→0.513 | +0.212 (+0.155, +0.275) | 0.503 / 0.390 / 0.527 | 121% | 67%→18% |
| small | k5-f0.3-bridge | 156 | 0.308→0.513 | +0.205 (+0.135, +0.276) | 0.503 / 0.427 / 0.533 | 139% | 71%→18% |
| small | k5-f0.5-standard | 228 | 0.303→0.526 | +0.224 (+0.167, +0.281) | 0.503 / 0.367 / 0.537 | 124% | 70%→18% |
| small | k5-f0.5-bridge | 159 | 0.321→0.547 | +0.226 (+0.157, +0.296) | 0.503 / 0.423 / 0.543 | 150% | 70%→19% |
| small | k8-fnone | 58 | 0.379→0.603 | +0.224 (+0.121, +0.328) | 0.503 / 0.480 / 0.523 | 186% | 66%→19% |
| small | k8-f0.3-standard | 120 | 0.325→0.492 | +0.167 (+0.100, +0.242) | 0.503 / 0.463 / 0.530 | 167% | 57%→24% |
| small | k8-f0.3-bridge | 61 | 0.361→0.590 | +0.230 (+0.131, +0.328) | 0.503 / 0.480 / 0.527 | 200% | 64%→23% |
| small | k8-f0.5-standard | 175 | 0.337→0.486 | +0.149 (+0.097, +0.200) | 0.503 / 0.457 / 0.543 | 186% | 61%→22% |
| small | k8-f0.5-bridge | 68 | 0.382→0.588 | +0.206 (+0.103, +0.324) | 0.503 / 0.503 / 0.550 | — | 68%→28% |
| small | k10-f0.3-standard | 78 | 0.321→0.436 | +0.115 (+0.026, +0.205) | 0.503 / 0.500 / 0.530 | 900% | 47%→31% |
| small | k10-f0.3-bridge | 3 | 0.000→0.000 | +0.000 (+0.000, +0.000) | 0.503 / 0.513 / 0.513 | — | 67%→33% |
| small | k10-f0.5-standard | 143 | 0.343→0.462 | +0.119 (+0.063, +0.182) | 0.503 / 0.490 / 0.547 | 425% | 58%→25% |
| small | k10-f0.5-bridge | 12 | 0.417→0.500 | +0.083 (-0.167, +0.333) | 0.503 / 0.540 / 0.543 | — | 67%→50% |
| large | k5-fnone | 103 | 0.252→0.592 | +0.340 (+0.252, +0.427) | 0.595 / 0.430 / 0.605 | 106% | 66%→19% |
| large | k5-f0.5-standard | 152 | 0.237→0.605 | +0.368 (+0.296, +0.447) | 0.595 / 0.340 / 0.620 | 110% | 68%→18% |
| large | k8-f0.3-standard | 83 | 0.301→0.566 | +0.265 (+0.157, +0.362) | 0.595 / 0.505 / 0.615 | 122% | 57%→24% |
| large | k8-f0.3-bridge | 42 | 0.286→0.667 | +0.381 (+0.238, +0.524) | 0.595 / 0.535 / 0.615 | 133% | 62%→26% |

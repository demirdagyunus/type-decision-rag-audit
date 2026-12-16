# 2Wiki: P0 → P4 by question type

P4 = Jev rerank (top-10) + Jev filter (bridge prompt, P(needed) ≥ 0.35, tag a13f14); P4o = Clef-Flash in the Jev slots at P(needed) ≥ 0.5. Answerable questions only. ΔEM is pipeline minus P0 on the same questions, 95% bootstrap CI. `all gold kept` is the share whose filtered context still has every supporting passage. The last two columns are EM on the questions that lost a supporting passage, for the pipeline and for P0.

## P4, G-small

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.329 | 0.314 | -0.014 [-0.100, +0.071] | 100.0% | 0 | — | — |
| compositional | 130 | 0.200 | 0.277 | +0.077 [+0.015, +0.146] | 96.2% | 5 | 0.200 | 0.000 |
| inference | 35 | 0.000 | 0.086 | +0.086 [+0.000, +0.200] | 97.1% | 1 | 0.000 | 0.000 |
| bridge_comparison | 65 | 0.723 | 0.769 | +0.046 [-0.077, +0.169] | 98.5% | 1 | 1.000 | 0.000 |
| all | 300 | 0.320 | 0.370 | +0.050 [+0.007, +0.093] | 97.7% | 7 | 0.286 | 0.000 |

## P4, G-large

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.857 | 0.871 | +0.014 [-0.029, +0.057] | 100.0% | 0 | — | — |
| compositional | 130 | 0.408 | 0.385 | -0.023 [-0.077, +0.023] | 96.2% | 5 | 0.000 | 0.200 |
| inference | 35 | 0.400 | 0.457 | +0.057 [-0.086, +0.200] | 97.1% | 1 | 0.000 | 0.000 |
| bridge_comparison | 65 | 0.785 | 0.800 | +0.015 [-0.077, +0.108] | 98.5% | 1 | 1.000 | 1.000 |
| all | 300 | 0.593 | 0.597 | +0.003 [-0.030, +0.040] | 97.7% | 7 | 0.143 | 0.286 |

## P4o, G-large

| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| comparison | 70 | 0.857 | 0.014 | -0.843 [-0.915, -0.757] | 0.0% | 70 | 0.014 | 0.857 |
| compositional | 130 | 0.408 | 0.054 | -0.354 [-0.438, -0.269] | 1.5% | 128 | 0.047 | 0.406 |
| inference | 35 | 0.400 | 0.114 | -0.286 [-0.457, -0.114] | 17.1% | 29 | 0.034 | 0.414 |
| bridge_comparison | 65 | 0.785 | 0.000 | -0.785 [-0.877, -0.677] | 0.0% | 65 | 0.000 | 0.785 |
| all | 300 | 0.593 | 0.040 | -0.553 [-0.607, -0.493] | 2.7% | 292 | 0.027 | 0.599 |


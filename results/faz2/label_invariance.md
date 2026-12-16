# Option-name invariance (Tang & Zheng checklist T3)

Same items as Block B (A2: 20 queries × 10 passages; A4: 150). Each noul question re-asked as a two-option Choice whose descriptions are the noul criteria: `semantic` names match the descriptions, `neutral` = A/B, `swapped` = the semantic names on the opposite descriptions, `reversed` = semantic names with the negative option first. Decision = P(option carrying the `true` description) ≥ 0.5. Flip = the yes/no decision differs from the reference.

## a2_filter — typesafe/jev-1.14

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 200 | 0 | 0.890 | 0.884 | 0.0% | 11.5% | 0.000 |
| semantic | 200 | 0 | 0.805 | 0.890 | 11.5% | 0.0% | 0.080 |
| neutral | 200 | 0 | 0.835 | 0.892 | 9.5% | 3.0% | 0.060 |
| swapped | 200 | 0 | 0.880 | 0.891 | 6.0% | 7.5% | 0.042 |
| reversed | 200 | 0 | 0.795 | 0.892 | 13.5% | 2.0% | 0.102 |

## a2_filter — cloudflare/clef-flash

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 200 | 0 | 0.830 | 0.769 | 0.0% | 3.5% | 0.000 |
| semantic | 200 | 0 | 0.815 | 0.767 | 3.5% | 0.0% | 0.040 |
| neutral | 200 | 0 | 0.830 | 0.759 | 5.0% | 4.5% | 0.046 |
| swapped | 200 | 0 | 0.765 | 0.781 | 20.5% | 20.0% | 0.148 |
| reversed | 200 | 0 | 0.810 | 0.783 | 5.0% | 3.5% | 0.041 |

## a4_abstention — typesafe/jev-1.14

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 150 | 0 | 0.827 | 0.881 | 0.0% | 2.7% | 0.000 |
| semantic | 150 | 0 | 0.827 | 0.890 | 2.7% | 0.0% | 0.061 |
| neutral | 150 | 0 | 0.807 | 0.885 | 2.0% | 3.3% | 0.054 |
| swapped | 150 | 0 | 0.767 | 0.871 | 16.7% | 14.0% | 0.149 |
| reversed | 150 | 0 | 0.827 | 0.894 | 2.7% | 4.0% | 0.059 |

## a4_abstention — cloudflare/clef-flash

| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic | mean abs ΔP vs noul |
|---|---:|---:|---:|---:|---:|---:|---:|
| noul (V1 log) | 150 | 0 | 0.773 | 0.896 | 0.0% | 2.0% | 0.000 |
| semantic | 150 | 0 | 0.767 | 0.891 | 2.0% | 0.0% | 0.043 |
| neutral | 150 | 0 | 0.787 | 0.894 | 1.3% | 2.0% | 0.039 |
| swapped | 150 | 0 | 0.740 | 0.865 | 10.0% | 8.0% | 0.163 |
| reversed | 150 | 0 | 0.767 | 0.896 | 4.7% | 4.0% | 0.049 |


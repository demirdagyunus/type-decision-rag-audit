# A6 — frontier judge against Jev

Same items on both sides. Jev rows are reused from Block A; the frontier judge is self-consistency (m2) on the 0–3 scale. Kappa binarises the frontier at ≥ 2 and Jev at 0.5 (graded: Jev's 0–3 level at ≥ 2). Graded relevance has 0/1/2 gold, so its AUROC treats 1 and 2 as relevant.

| task | judge | items | Spearman | AUROC | kappa | $/item | Jev cost ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| relevance | anthropic/claude-sonnet-5.5 | 100 | 0.622 | 0.929 | 0.696 | $0.006792 | 1.000 |
| relevance | typesafe/jev-1.14 | 100 | 0.566 | 0.907 | 0.625 | $0.000022 | 0.003 |
| graded | anthropic/claude-sonnet-5.5 | 50 | 0.600 | 0.912 | 0.552 | $0.008784 | 1.000 |
| graded | typesafe/jev-1.14 | 50 | 0.602 | 1.000 | 0.811 | $0.000029 | 0.003 |
| faithfulness | anthropic/claude-sonnet-5.5 | 20 | 0.585 | 0.808 | 0.342 | $0.015888 | 1.000 |
| faithfulness | typesafe/jev-1.14 | 20 | 0.510 | 0.808 | 0.340 | $0.000236 | 0.015 |

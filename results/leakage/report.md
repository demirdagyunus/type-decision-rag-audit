# Surface-cue leakage check (roadmap 1.5)

Logistic regression on surface features only, 5-fold CV grouped by question (a question and its gold-removed copy share a fold). AUROC for answerable vs gold-removed. `count`/`length` are construction artifacts; `overlap`/`tfidf` drop partly because the evidence is genuinely gone.

## hotpotqa
P5 context rebuilt from the log; passage count differs from the logged `n_passages` for 0 questions.

### pool (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.820 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.820 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 10.000 | 8.000 |
| context_chars | 5718.397 | 4798.640 |
| mean_passage_chars | 571.840 | 599.830 |
| q_coverage | 0.919 | 0.765 |
| max_passage_coverage | 0.663 | 0.548 |
| mean_passage_coverage | 0.444 | 0.427 |
| tfidf_max | 0.425 | 0.299 |
| tfidf_mean | 0.238 | 0.204 |
| tfidf_concat | 0.276 | 0.226 |

### p5 (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 0.759 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 0.716 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 0.737 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.872 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.871 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 0.900 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| **Jev P(sufficient)** | **0.945** [0.915, 0.972] | n=375 |
| Jev, within equal passage count | 0.928 | strata with both classes, n=256 |
| all surface + Jev (LR) | 0.952 | vs 0.900 surface alone |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 6.337 | 3.453 |
| context_chars | 3247.307 | 1842.347 |
| mean_passage_chars | 508.270 | 418.459 |
| q_coverage | 0.871 | 0.520 |
| max_passage_coverage | 0.652 | 0.406 |
| mean_passage_coverage | 0.475 | 0.357 |
| tfidf_max | 0.419 | 0.232 |
| tfidf_mean | 0.269 | 0.180 |
| tfidf_concat | 0.317 | 0.197 |

## 2wiki
P5 context rebuilt from the log; passage count differs from the logged `n_passages` for 0 questions.

### pool (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.878 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.890 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 1.000 | leaks (> 0.7: roadmap rule, weaken abstention claims) |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 10.000 | 7.493 |
| context_chars | 3747.317 | 2596.667 |
| mean_passage_chars | 374.732 | 340.866 |
| q_coverage | 0.864 | 0.608 |
| max_passage_coverage | 0.579 | 0.437 |
| mean_passage_coverage | 0.319 | 0.289 |
| tfidf_max | 0.440 | 0.259 |
| tfidf_mean | 0.172 | 0.140 |
| tfidf_concat | 0.268 | 0.180 |

### p5 (n=375, 75 gold-removed)

| features | AUROC | reading |
|---|---|---|
| count | 0.839 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| length | 0.835 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| count+length (artifacts only) | 0.844 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| overlap | 0.920 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| tfidf | 0.916 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| all surface | 0.940 | leaks (> 0.7: roadmap rule, weaken abstention claims) |
| **Jev P(sufficient)** | **0.960** [0.939, 0.978] | n=375 |
| Jev, within equal passage count | 0.887 | strata with both classes, n=279 |
| all surface + Jev (LR) | 0.979 | vs 0.940 surface alone |

| feature | answerable | gold-removed |
|---|---|---|
| n_passages | 5.577 | 2.147 |
| context_chars | 2420.657 | 954.093 |
| mean_passage_chars | 473.695 | 267.396 |
| q_coverage | 0.783 | 0.361 |
| max_passage_coverage | 0.577 | 0.314 |
| mean_passage_coverage | 0.399 | 0.275 |
| tfidf_max | 0.440 | 0.186 |
| tfidf_mean | 0.240 | 0.144 |
| tfidf_concat | 0.310 | 0.154 |


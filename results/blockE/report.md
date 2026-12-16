# Block E — application check

No production logs and no live traffic were available. The plan's fallback is a labeled English HotpotQA workflow: 100 answerable questions and 25 gold-removed copies, the same set Block C already ran. Live shadow (2–4 weeks), blind human review and the optional A/B were not run. User metrics such as accept rate and thumbs are not in these logs.

English multi-hop question answering over a fixed 10-passage pool, with a short gold answer and supporting-passage ids. Strata are answerable and gold-removed. This is the labeled stand-in, not a customer workflow.

Robustness spend $0.011. Replay, the error classes and the threshold sweep are recomputed from the Block C logs.

## E1 Gold set

100 answerable and 25 gold-removed. Labels are the HotpotQA short answers and supporting-passage ids, not a new human pass. The plan's 300–1000 production queries were not available.

## E2 Offline replay

P0 is the generator with no Jev decisions. P5 adds Jev rerank, filter and abstention. P9 is the same stages with a cheap LLM. EM on gold-removed questions is 0 by definition; the number that matters there is the abstain rate.

| pipeline | generator | stratum | n | EM | abstain | API $/query | p95 ms |
|---|---|---|---:|---:|---:|---:|---:|
| P0 | large | answerable | 100 | 0.660 | 0% | $0.0045 | 2281 |
| P0 | large | gold-removed | 25 | 0.000 | 0% | $0.0040 | 2242 |
| P0 | small | answerable | 100 | 0.510 | 0% | $0.0002 | 3119 |
| P0 | small | gold-removed | 25 | 0.000 | 0% | $0.0001 | 2876 |
| P5 | large | answerable | 100 | 0.620 | 12% | $0.0016 | 2883 |
| P5 | large | gold-removed | 25 | 0.000 | 88% | $0.0005 | 1379 |
| P5 | small | answerable | 100 | 0.540 | 12% | $0.0004 | 2181 |
| P5 | small | gold-removed | 25 | 0.000 | 88% | $0.0003 | 1362 |
| P9 | large | answerable | 100 | 0.250 | 61% | $0.0017 | 6639 |
| P9 | large | gold-removed | 25 | 0.000 | 96% | $0.0012 | 3318 |
| P9 | small | answerable | 100 | 0.200 | 61% | $0.0013 | 6466 |
| P9 | small | gold-removed | 25 | 0.000 | 96% | $0.0012 | 3318 |

## E3 Robustness

Each flip is a changed abstention label against that question's own baseline. Option order compares a two-way choice with the same options swapped.

| condition | n | decision flips | gold-removed still abstaining |
|---|---:|---:|---:|
| paraphrase | 12 | 0% | 100% |
| noise | 12 | 0% | 100% |
| contradiction | 12 | 8% | 100% |
| injection | 12 | 0% | 100% |
| long | 12 | 67% | 100% |
| table | 12 | 0% | 100% |
| code | 12 | 0% | 100% |
| option order | 12 | 0% | — |

## E4 Shadow

A live shadow was not run. On this gold set the stand-in is the gap between P0, which always answers, and P5, which abstains. That gap is the abstain rate in the replay table. It is not a calibration on production traffic, and it is not a 2–4 week sample.

## E5 Thresholds

| threshold | coverage | EM when covered | true abstention | false abstention |
|---:|---:|---:|---:|---:|
| 0.60 | 65% | 0.734 | 92% | 21% |
| 0.70 | 60% | 0.743 | 96% | 26% |
| 0.80 | 58% | 0.750 | 100% | 28% |
| 0.90 | 50% | 0.758 | 100% | 38% |
| 0.95 | 39% | 0.776 | 100% | 51% |

Recommended operating threshold: 0.60. It is the lowest grid point whose gold-removed catch rate is at least 90%.

## E6 Error classes

Counted from the labeled set. There was no blind human comparison, so these rates are not a human error study.

- False positive relevance (a non-supporting passage kept): 12% of scored non-supporting passages.
- False negative relevance (a supporting passage scored and dropped): 26%.
- Supporting passages that never reached the filter: 4%.
- Unnecessary abstention on answerable questions: 12%.
- Missed hallucination (Jev judge called the answer faithful, exact match is 0): 26%.
- Wrong routing (sent to the small generator, and only the large one was right): 17%.
- High-confidence wrong abstention decision: 5%.

## E7 A/B

Not run. Accept rate, feedback and follow-up rate are not in the logs.

## E8 Regression

Status `established`, change rate 0%. The first run freezes the baseline labels. A later model version alarms when more than 5% of those labels move.

## Cost of ownership

The decision questions are versioned specs in this repo. Changing a threshold is a config edit and a replay of these logs. Vendor risk is a price change, which Block C reprices from stored token counts, or an outage, which Block D's fallback covers by keeping retrieval order.

## Template checks that this block can speak to

K8, shadow deviation within 3% of the gold set, is not measurable without live traffic.

K9: large-generator P5 EM 0.620 at $0.0016 per query, P9 EM 0.250 at $0.0017 per query. P5 is ahead on quality or API cost.


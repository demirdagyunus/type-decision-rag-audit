# Block D — serving

Jev is measured as a hosted service through OpenRouter. Figures are the pinned route's latency, not a GPU profile. The plan's soak is 30–60 minutes; this run held 4 concurrent calls for 180 seconds and compares the first half of that window with the second.

Logged spend $0.078. Mean latency is listed beside the percentiles and is not the headline number.

## D1 Latency

| factor | level | n | p50 | p95 | p99 | mean | server p50 | network share | errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | warm | 16 | 410 | 658 | 658 | 454 | — | — | 0 |
| chunks | 1 | 8 | 306 | 399 | 399 | 323 | — | — | 0 |
| chunks | 20 | 8 | 444 | 1094 | 1094 | 561 | — | — | 0 |
| chunks | 50 | 8 | 515 | 556 | 556 | 522 | — | — | 0 |
| primitive | choice10 | 8 | 422 | 653 | 653 | 453 | — | — | 0 |
| primitive | choice2 | 8 | 415 | 524 | 524 | 434 | — | — | 0 |
| primitive | score | 8 | 374 | 497 | 497 | 387 | — | — | 0 |
| questions | 20 | 8 | 397 | 501 | 501 | 427 | — | — | 0 |
| questions | 5 | 8 | 348 | 476 | 476 | 371 | — | — | 0 |
| questions | 50 | 8 | 521 | 1731 | 1731 | 643 | — | — | 0 |
| temperature | cold | 1 | 870 | 870 | 870 | 870 | — | — | 0 |
| tokens | 1000 | 8 | 336 | 402 | 402 | 346 | — | — | 0 |
| tokens | 16000 | 8 | 630 | 1146 | 1146 | 755 | — | — | 0 |
| tokens | 30000 | 8 | 954 | 1016 | 1016 | 947 | — | — | 0 |
| tokens | 4000 | 8 | 398 | 411 | 411 | 393 | — | — | 0 |

Server time is taken from the response body or a Server-Timing header. A dash means the response did not carry one, so the network share cannot be split off.

## D2 Load

| concurrency | QPS | p95 ms | error rate | |
|---:|---:|---:|---:|---|
| 1 | 3.08 | 344 | 0.0% |  |
| 8 | 13.38 | 674 | 0.0% |  |
| 32 | 37.77 | 823 | 0.0% | knee |
| 64 | 45.02 | 1272 | 0.0% |  |
| 128 | 36.49 | 4277 | 0.0% |  |

Latency knee: 32.

Soak calls: 2073. Error rate 0.00%. p50 first half 333 ms, second half 320 ms.

Burst p95 1844 ms against steady concurrency-64 p95 1272 ms.

429 responses: 0. Recovery call status 200 in 411 ms.

## D3 Batching

| strategy | calls | p50 ms | cost | gold rank | fits 32k |
|---|---:|---:|---:|---:|---|
| S1 | 1 | 666 | $0.0004 | 1 | yes |
| S2 | 50 | 618 | $0.0010 | 1 | yes |
| S3 | 5 | 459 | $0.0005 | 1 | yes |

Spearman correlation of S1 and S2 scores is 0.01. A value near 1 means packing the chunks into one payload did not reshuffle them.

## D4 Reliability

10 repeats. Decision change rate 0.0%. Probability standard deviation 0.0030.

| mode | status | class | parseable | message |
|---|---:|---|---|---|
| malformed | 400 | bad_request | True | {"error":{"message":"[\n  {\n    \"code\": \"invalid_union\",\n    \"errors\": [],\n    \"note\": \"No matching discrimi |
| overflow | 200 | ok | True |  |
| timeout | 0 | timeout | True |  |

5xx responses observed across the block: 0.
The oversized payload was accepted (55512 input tokens billed), so the context ceiling sits above that request.

Fallback when the host is down: kept retrieval order.

Providers observed on successful metadata: TypeSafe.
One provider served the run.

## Go / no-go template

K6 decision-step p95 is 658 ms against 800 ms: inside the template. The end-to-end +15% clause needs a pipeline latency this block does not collect.

K7 soak error rate 0.00% against 0.5%: inside the template. Fallback works.


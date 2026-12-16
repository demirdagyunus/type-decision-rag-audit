# Filter threshold on the test sets: gold kept (offline, from P4 logs)

Thresholds from `filter_v2_dev.json` (rule sha256 1792e98039e9a8e5). Same Jev scores as the P4 runs; only the threshold changes. EM needs `c run --filter-v2`.

| setting | test answerable | old thr | old all-gold kept | old passages kept | new thr | new all-gold kept | new passages kept | new tokens kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| original | 100 | 0.3 | 79.8% | 37.1% | 0.1 | 98.0% | 55.1% | 53.6% |
| hotpotqa | 300 | 0.5 | 96.0% | 63.4% | 0.55 | 94.7% | 59.2% | 57.9% |
| 2wiki | 300 | 0.5 | 92.0% | 55.8% | 0.35 | 97.7% | 67.3% | 68.7% |

# Abstain threshold on the new dev sets (roadmap 1.3)

Pre-registered rule (sha256 b6ccbf0015ff80fc): highest true abstention with false abstention ≤ 5%, grid 0.0–1.0 step 0.01, ties to the lowest threshold.

| setting | dev (ans / removed) | invalid | old threshold | old false / true abs | new threshold | new false / true abs |
|---|---|---:|---:|---|---:|---|
| original | 200 / 75 | 0 | 0.4 | 24.5% / 94.7% | 0.07 | 4.0% / 60.0% |
| hotpotqa | 200 / 75 | 0 | 0.65 | 15.0% / 98.7% | 0.25 | 4.5% / 92.0% |
| 2wiki | 200 / 75 | 0 | 0.3 | 10.5% / 92.0% | 0.11 | 5.0% / 64.0% |

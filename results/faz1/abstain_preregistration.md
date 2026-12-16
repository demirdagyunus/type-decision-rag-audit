# Abstain threshold — pre-registered rule (roadmap 1.3)

Written 2026-11-27, before any dev-set call for this experiment was made. The selection
code (`jevbench.roles.blockC.abstain_v2`) reads `abstain_preregistration.json` next to this
file and refuses to select if the rule there differs from the one it applies.

## Dev sets

- Per dataset (HotpotQA, 2WikiMultihopQA): 200 answerable questions plus 75 gold-removed
  copies (the first 75 answerable, supporting passages dropped), the same 4:1 ratio and the
  same construction as the test sets. 275 items per dataset.
- Questions are drawn with seed 42 from the dataset's validation split after removing every
  question of the three Block C test sets (the original 100-question set and both
  300-question expansion sets). The old 50-question calibration dev sets may overlap.
- HotpotQA has two context settings, because the original test set and the expansion test
  set use different rerank/filter settings: `original` (top-8, standard filter at 0.3) and
  `hotpotqa` (top-10, bridge filter at 0.5). 2Wiki has one (`2wiki`, top-10, bridge 0.5).
  The context for the sufficiency question is the P5 context (Jev rerank → top-k → Jev
  filter), exactly as in the test pipelines.

## Rule

- Candidate thresholds: 0.00, 0.01, …, 1.00.
- Abstain when P(sufficient) < threshold. An invalid answer (no probability) does not
  abstain (fails open), as in the pipelines.
- False abstention = share of answerable dev questions that abstain.
  True abstention = share of gold-removed dev questions that abstain.
- Choose the threshold with the highest true abstention among those with false
  abstention ≤ 5%. Ties go to the lowest threshold.
- If no threshold other than 0 meets the constraint, the threshold is 0 (never abstain)
  and that is reported as the result.

## What is rerun with the chosen thresholds

P5 and P6 on the three test sets (original HotpotQA, HotpotQA expansion, 2Wiki expansion)
with G-small and G-large (P6 is routed). Logged under `c_a13_*` and `cx_<dataset>_a13_*`;
the old P5/P6 logs are kept. Threshold-free metrics (AURC, E-AURC, coverage–risk curve)
come from the P5 sufficiency probabilities and the P4 answers on the same context.

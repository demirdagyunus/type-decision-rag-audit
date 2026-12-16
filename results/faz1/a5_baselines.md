# A5 task-specific baselines (roadmap 1.4)

Items: 50 answers / 355 claims (18 hallucinated answers, 30 unsupported claims), the Block B A5 test subset. Positive class = unsupported / hallucinated. Answer = hallucinated when any claim is unsupported. Threshold 0.5 fixed in advance (no tuning on test). 95% CIs resample answers (1000 draws, seed 42); Δ is paired against Jev on the same draws. Jev and LLM rows are re-scored from the Block B V1 logs with invalid outputs counted as wrong; their claim F1 matches results/blockB/report.md.

## Headline

| system | claim F1 [95% CI] | Δ claim F1 vs Jev [95% CI] | answer F1 [95% CI] | Δ answer F1 vs Jev [95% CI] |
|---|---|---|---|---|
| lettucedetect/span | 0.638 [0.484, 0.765] | +0.398 [+0.261, +0.522] | 0.829 [0.686, 0.933] | +0.135 [-0.005, +0.280] |
| hhem/claim | 0.319 [0.175, 0.439] | +0.080 [-0.069, +0.226] | 0.642 [0.478, 0.774] | -0.052 [-0.162, +0.057] |
| typesafe/jev-1.14 | 0.239 [0.139, 0.328] | — | 0.694 [0.522, 0.821] | — |
| openai/gpt-oss-120b | 0.568 [0.458, 0.667] | +0.329 [+0.212, +0.435] | 0.750 [0.583, 0.875] | +0.056 [-0.012, +0.148] |

## All systems

| system | kind | claim F1 [95% CI] | P | R | Acc | AUROC | answer F1 [95% CI] | P | R | Acc |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| lettucedetect/span | detector | 0.638 [0.484, 0.765] | 0.564 | 0.733 | 0.930 | 0.857 [0.761, 0.941] | 0.829 [0.686, 0.933] | 0.739 | 0.944 | 0.860 |
| lettucedetect/span-ctx | detector | 0.585 [0.423, 0.707] | 0.543 | 0.633 | 0.924 | 0.805 [0.713, 0.891] | 0.800 [0.636, 0.909] | 0.727 | 0.889 | 0.840 |
| lettucedetect/per-claim | detector | 0.620 [0.456, 0.750] | 0.537 | 0.733 | 0.924 | 0.852 [0.758, 0.935] | 0.829 [0.667, 0.938] | 0.739 | 0.944 | 0.860 |
| hhem/claim | detector | 0.319 [0.175, 0.439] | 0.213 | 0.633 | 0.772 | 0.778 [0.671, 0.866] | 0.642 [0.478, 0.774] | 0.486 | 0.944 | 0.620 |
| hhem/answer | detector | — | — | — | — | — | 0.611 [0.387, 0.788] | 0.611 | 0.611 | 0.720 |
| typesafe/jev-1.14 | jev | 0.239 [0.139, 0.328] | 0.161 | 0.467 | 0.749 | 0.737 [0.649, 0.829] | 0.694 [0.522, 0.821] | 0.548 | 0.944 | 0.700 |
| anthropic/claude-haiku-5.5 | llm | 0.371 [0.269, 0.468] | 0.231 | 0.933 | 0.732 | 0.824 [0.763, 0.879] | 0.621 [0.449, 0.754] | 0.450 | 1.000 | 0.560 |
| anthropic/claude-opus-5.5 | llm | 0.467 [0.356, 0.561] | 0.311 | 0.933 | 0.820 | 0.871 [0.823, 0.919] | 0.720 [0.558, 0.844] | 0.562 | 1.000 | 0.720 |
| anthropic/claude-sonnet-5.5 | llm | 0.424 [0.318, 0.511] | 0.275 | 0.933 | 0.786 | 0.853 [0.801, 0.900] | 0.667 [0.500, 0.800] | 0.500 | 1.000 | 0.640 |
| meta-llama/llama-3.3-70b-instruct | llm | 0.495 [0.379, 0.591] | 0.358 | 0.800 | 0.862 | 0.905 [0.850, 0.953] | 0.783 [0.622, 0.902] | 0.643 | 1.000 | 0.800 |
| openai/gpt-5.4-nano | llm | 0.412 [0.304, 0.503] | 0.267 | 0.900 | 0.783 | 0.836 [0.780, 0.892] | 0.679 [0.518, 0.814] | 0.514 | 1.000 | 0.660 |
| openai/gpt-oss-120b | llm | 0.568 [0.458, 0.667] | 0.415 | 0.900 | 0.885 | 0.892 [0.838, 0.947] | 0.750 [0.583, 0.875] | 0.600 | 1.000 | 0.760 |
| qwen/qwen3-14b | llm | 0.507 [0.353, 0.645] | 0.422 | 0.633 | 0.896 | 0.905 [0.850, 0.954] | 0.789 [0.615, 0.920] | 0.750 | 0.833 | 0.840 |
| qwen/qwen3-30b-a3b-instruct-2507 | llm | 0.566 [0.412, 0.688] | 0.652 | 0.500 | 0.935 | 0.738 [0.660, 0.806] | 0.765 [0.593, 0.905] | 0.812 | 0.722 | 0.840 |

## Notes

- Headline LettuceDetect mapping is `span`: the whole answer is scored once and a claim is unsupported when a predicted span overlaps its sentence. This is the input the model was trained on (RAGTruth source prompt + full response) and mirrors how the gold claim labels are built from RAGTruth spans. `per-claim` strips each sentence of its neighbours, which the token classifier never saw in training.
- `span-ctx` swaps the RAGTruth prompt for the context string Jev and the LLMs received (for QA and Data2txt that is the JSON-dumped source_info, without the task instruction).
- LettuceDetect was fine-tuned on the RAGTruth train split. These items are RAGTruth test responses, and RAGTruth splits by source (no source_id is in both splits), but the detector is in-domain: same generators, prompts and annotation guidelines. No prompt or threshold was tuned on these items for any row.
- HHEM premise is the same context string Jev saw; hypothesis is the claim sentence (`hhem/claim`) or the whole answer (`hhem/answer`, answer-level only). Threshold 0.5 is the model card's.
- AUROC for LettuceDetect uses the maximum span confidence over a claim (0 when no span overlaps), so it is a coarse ranking; HHEM uses 1 − consistency; LLMs use 1 − P(supported).
- HHEM inputs run past the flan-t5 tokenizer's nominal 512 tokens (transformers warns); HHEM-2.1-open is documented as unbounded-length (T5 relative positions) and its `predict` does not truncate.

## Models

- lettucedetect: `{"model": "KRLabsOrg/lettucedect-base-modernbert-en-v1", "revision": "bbd77832f52f9bd87546a3924c032467921f5c34", "package_version": "0.2.3", "device": "mps", "max_length": 4096, "answers_truncated": 0, "seconds": 51.5}`
- hhem: `{"model": "vectara/hallucination_evaluation_model", "revision": "de9a5e6ba9ba49531a022dba17e35ffeb2a6fad8", "tokenizer": "google/flan-t5-base", "tokenizer_revision": "7bcac572ce56db69c1ea7c8af255c5d7c9672fc2", "device": "mps", "threshold": 0.5, "premise": "the Block B context string (same as Jev)", "seconds": 40.0}`

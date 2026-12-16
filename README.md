# jevbench

Evaluation harness for [Jev](https://openrouter.ai/docs/guides/community/jev), TypeSafe's System One
decision model, in the decision roles of a RAG pipeline. It implements Block A of the
*Jev RAG Evaluation Test Plan* (v1.0): reranking, relevance filtering, retrieval routing,
answerability, groundedness, and offline judging.

Jev is called through the OpenRouter Decisions API (`POST /api/alpha/decisions`), the same
route the comparison LLMs use, so latency and cost are measured under one provider. The
direct TypeSafe API is available as a second backend for the Block D latency work.

## Paper

This repository holds the code and summarised results behind *Decision Accuracy Is Not Answer
Quality: An End-to-End Audit of a Typed Decision Model in Retrieval-Augmented Generation*.
[`paper/README.md`](paper/README.md) maps each figure and table to the script and result file
that produce it. Raw call logs (`runs/`), datasets (`data/`) and candidate caches (`cache/`)
are not tracked; the summaries under `results/` are.

## Layout

```
configs/        model pool and per-role sample sizes, seeds, thresholds
src/jevbench/
  clients/      Jev Decisions client, OpenRouter chat client, retry, response cache
  engine/       DecisionItem + QuestionSpec, Jev and LLM runners, JSONL logging
  data/         BEIR, HotpotQA, NQ-open, SQuAD 2.0, RAGTruth loaders
  retrieval/    BM25 and dense (bge-base) candidate generation
  baselines/    bge-reranker-v2-m3, DeBERTa NLI, HHEM (optional extra)
  roles/        a1_rerank … a6_judge, blockB through blockE: items, specs, metrics, runners
  metrics/      ranking, classification, calibration, selective, agreement, bootstrap
  analysis/     Markdown reports and Pareto points, rebuilt from the logs
```

Every API call is one row in `runs/<run_id>/calls.jsonl`. Reports read only those rows.

## Setup

```bash
uv sync --extra dev --extra retrieval
cp .env.example .env   # set OPENROUTER_API_KEY
```

## Usage

```bash
uv run jevbench smoke                                   # one live Jev call
uv run jevbench candidates scifact                      # BM25 + dense pools
uv run jevbench run a1 --dataset scifact --split dev --limit 20
uv run jevbench run a2 --split dev --limit 20
uv run jevbench report <run_id>
```

Roles: `a1` (needs `candidates` first), `a2`, `a3a`, `a3b`, `a4`, `a5` (needs
`--source-dir` pointing at the RAGTruth `response.jsonl` / `source_info.jsonl`).

A6 reuses the A2 and A5 logs and adds a frontier LLM judge through
`roles/a6_judge/run.py`.

## Block B

Block B runs the same decisions head-to-head against the LLM pool in
`configs/blockB.yaml`. Every model, Jev included, runs live on the same subset
(set `jev.variants: {}` to copy Jev's rows from Block A instead). A budget guard stops
the run before the cap in that file.

The report counts invalid or failed outputs as wrong, computes each 95% CI by
resampling whole units (queries, answers or examples) and recomputing the role's own
metric, and gives each model a paired difference against Jev with a verdict: better,
worse, equivalent (90% CI inside ±`equivalence_margin`) or inconclusive, plus the
minimum detectable difference for that sample size.

```bash
uv run jevbench probe-models            # pin one provider per model
uv run jevbench b estimate              # projected cost, no calls
uv run jevbench b tune                  # one prompt style per model family, on dev
uv run jevbench b run a3b --variants V1
uv run jevbench b repeat a3b
uv run jevbench b paraphrase a3b
uv run jevbench b report                # tables and Pareto charts in results/blockB
```

`a5_groundedness` needs `--source-dir` pointing at the RAGTruth files, as in Block A.

## Block C

Block C runs the same HotpotQA questions through ten RAG pipelines, from a plain
top-10 generator (P0) up to rerank, filter, abstention, routing and a groundedness
judge. Jev and a cheap LLM take the decision slots (P5 against P9). Two generators
are configured in `configs/blockC.yaml`. NQ is not in this block: it needs a
Wikipedia index. A budget guard stops the run at the cap in that file.

The rerank score rule (relevance alone, or merged with a multi-hop bridge question)
and the routing question and P(large) threshold are chosen on the A2 dev split by
`c calibrate`, which writes `results/blockC/calibration.md`; copy the choices into
`configs/blockC.yaml` before `c run`.

```bash
uv run jevbench c estimate
uv run jevbench c calibrate       # dev split only
uv run jevbench c run --generator small
uv run jevbench c run --generator large
uv run jevbench c report          # results/blockC/report.md and the cost/EM charts
```

The expansion runs use larger, independent test sets on HotpotQA (A2 test minus the
original 100 questions) and 2WikiMultihopQA. Top-k, filter, abstention and routing are
chosen per dataset on its dev split; `c run --dataset` reads them from
`results/blockC/calibration_<dataset>.json`. `c evidence` is the controlled
evidence-loss experiment: the same questions under top-k × filter threshold × standard
or bridge-aware filter prompt, each with a gold-reinserted copy.

```bash
uv run jevbench c calibrate-suite 2wiki      # dev split only
uv run jevbench c run --dataset 2wiki --generator both
uv run jevbench c evidence 2wiki             # results/blockC/evidence_2wiki.md
uv run jevbench c report                     # also writes report_<dataset>.md
```

The report keeps API spend, local compute (the cross-encoder's measured wall time at
the hourly rates in `compute_cost`) and the hypothetical human-handoff cost in
separate columns.

## Block D

Block D measures Jev as a hosted service: latency across input size, question
count and primitive, a concurrency sweep, a short soak, burst and rate-limit
recovery, three rerank batching strategies, and a fallback that keeps retrieval
order when the host is down. Calls are not read from the disk cache, so the
latency is the live one. The plan's soak is 30–60 minutes; `configs/blockD.yaml`
sets a shorter window.

```bash
uv run jevbench d estimate
uv run jevbench d run
uv run jevbench d report          # results/blockD/report.md
```

## Block E

Block E checks the pipelines on a labeled English question set. There is no
production log, so the set is the HotpotQA slice Block C already ran, and the
report says that live shadow, human review and A/B were not run. The new calls
are the robustness probes in `configs/blockE.yaml`.

```bash
uv run jevbench e estimate
uv run jevbench e run
uv run jevbench e report          # results/blockE/report.md
```

## Tests

```bash
uv run pytest
```

The tests cover the metric math, logprob extraction, response parsing, claim alignment,
sampling, and the per-role scoring. They make no network calls.

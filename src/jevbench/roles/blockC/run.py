"""Run the Block C pipelines and write one JSONL log per pipeline and generator.

Stage results are memoised across pipelines. The first pipeline to need a stage
pays for it (`cached` stays false). Later pipelines copy the rows with `cached`
set, so the budget counts the call once and each pipeline's trace still carries
the price of running that stage.
"""

import asyncio
import copy
import json
import time
from typing import Any

from jevbench.baselines.cross_encoder import CrossEncoderScorer
from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.data.types import Passage, QAExample
from jevbench.engine.budget import Budget, block_c_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockC.calibrate import calibration_path
from jevbench.roles.blockC.estimate import project_plan
from jevbench.roles.blockC.metrics import score_answer
from jevbench.roles.blockC.pipelines import CORE, PipelineConfig, build_pipelines
from jevbench.roles.blockC.queries import load_block_c_examples, suite_examples
from jevbench.roles.blockC.stages import (
    StageDeps,
    abstain,
    context_tokens,
    filter_passages,
    generate,
    judge,
    rerank,
    route,
)
from jevbench.settings import Settings, get_settings


class Memo:
    """Remember a stage's value, rows and wall time for the rest of the run."""

    def __init__(self) -> None:
        self._store: dict[tuple, tuple[Any, list[CallLog], float]] = {}

    def recall(self, key: tuple, run_id: str, variant: str) -> tuple[Any, list[CallLog], float] | None:
        hit = self._store.get(key)
        if hit is None:
            return None
        value, rows, elapsed = hit
        clones = []
        for row in rows:
            clone = row.model_copy(deep=True)
            clone.run_id = run_id
            clone.variant = variant
            clone.cached = True
            clones.append(clone)
        return value, clones, elapsed

    def remember(self, key: tuple, value: Any, rows: list[CallLog], elapsed: float) -> None:
        stored = list(value) if isinstance(value, list) else value
        self._store[key] = (stored, rows, elapsed)


async def _cached(memo: Memo, key: tuple, deps: StageDeps, factory: Any) -> tuple[Any, list[CallLog], float]:
    hit = memo.recall(key, deps.run_id, deps.variant)
    if hit is not None:
        return hit
    started = time.perf_counter()
    value, rows = await factory()
    elapsed = (time.perf_counter() - started) * 1000
    memo.remember(key, value, rows, elapsed)
    return value, rows, elapsed


def _doc_ids(passages: list[Passage]) -> tuple[str, ...]:
    return tuple(passage.doc_id for passage in passages)


def _stage_cost(rows: list[CallLog]) -> dict[str, float]:
    totals: dict[str, float] = {}
    for row in rows:
        totals[row.role] = totals.get(row.role, 0.0) + row.cost_usd
    return totals


def _jev_usage(rows: list[CallLog], jev_model: str) -> tuple[float, int]:
    # Clef rows also come through the Decisions API (prob_method "jev"); they are not Jev usage
    # and must not be repriced at Jev's list price.
    chosen = [row for row in rows if row.model_requested == jev_model
              or (row.prob_method == "jev" and row.model_requested in ("", None))]
    return sum(row.cost_usd for row in chosen), sum(row.input_tokens for row in chosen)


async def run_query(
    example: QAExample,
    pipeline: PipelineConfig,
    size: str,
    deps: StageDeps,
    memo: Memo,
) -> list[CallLog]:
    rows: list[CallLog] = []
    elapsed = 0.0
    if pipeline.reranker == "none":
        passages = list(example.passages[: pipeline.top_k])
    else:
        passages, stage_rows, stage_ms = await _cached(
            memo, ("rerank", pipeline.reranker, example.example_id), deps,
            lambda: rerank(example, pipeline.reranker, pipeline.top_k, deps),
        )
        rows.extend(stage_rows)
        elapsed += stage_ms

    if pipeline.filter != "none":
        passages, stage_rows, stage_ms = await _cached(
            memo, ("filter", pipeline.filter, example.example_id, _doc_ids(passages)), deps,
            lambda: filter_passages(example, passages, pipeline.filter, deps),  # type: ignore[arg-type]
        )
        rows.extend(stage_rows)
        elapsed += stage_ms

    abstained = False
    if pipeline.abstain != "none":
        abstained, stage_rows, stage_ms = await _cached(
            memo, ("abstain", pipeline.abstain, example.example_id, _doc_ids(passages)), deps,
            lambda: abstain(example, passages, pipeline.abstain, deps),  # type: ignore[arg-type]
        )
        rows.extend(stage_rows)
        elapsed += stage_ms

    routed_to = ""
    model = deps.cfg["generators"][size]
    if pipeline.route and not abstained:
        routed_to, stage_rows, stage_ms = await _cached(
            memo, ("route", example.example_id, _doc_ids(passages)), deps,
            lambda: route(example, passages, deps),
        )
        rows.extend(stage_rows)
        elapsed += stage_ms
        model = deps.cfg["generators"][routed_to]

    answer = ""
    if not abstained:
        answer, stage_rows, stage_ms = await _cached(
            memo, ("gen", model, example.example_id, _doc_ids(passages)), deps,
            lambda: generate(example, passages, model, deps),
        )
        rows.extend(stage_rows)
        elapsed += stage_ms

    faithful: bool | None = None
    if pipeline.judge != "none" and not abstained:
        faithful, stage_rows, stage_ms = await _cached(
            memo, ("judge", pipeline.judge, example.example_id, answer, _doc_ids(passages)), deps,
            lambda: judge(example, passages, answer, pipeline.judge, deps),  # type: ignore[arg-type]
        )
        rows.extend(stage_rows)
        elapsed += stage_ms

    em, f1 = score_answer(
        answer, example.answers, answerable=bool(example.answerable), abstained=abstained,
    )
    jev_cost, jev_tokens = _jev_usage(rows, deps.jev_model)
    # The dollars live on the stage rows. The trace repeats them for the report and
    # keeps cost_usd at 0 so the budget, which sums every row, does not count them twice.
    api_cost = sum(row.cost_usd for row in rows)
    rows.append(CallLog(
        run_id=deps.run_id, test_block="C", role="trace", variant=pipeline.name,
        example_id=example.example_id, dataset=example.dataset, stratum=example.stratum,
        model_requested=model, decision=answer, valid_output=True, cost_usd=0.0,
        latency_ms=elapsed, gold_label=example.answers[0] if example.answers else None,
        meta={
            "question_id": example.example_id,
            "answer": answer,
            "em": em,
            "f1": f1,
            "abstained": abstained,
            "routed_to": routed_to,
            "faithful": faithful,
            "context_tokens": context_tokens(passages),
            "answerable": bool(example.answerable),
            "generator_size": "routed" if pipeline.route else size,
            "stage_cost": _stage_cost(rows),
            "api_cost_usd": api_cost,
            "jev_cost_usd": jev_cost,
            "jev_input_tokens": jev_tokens,
            "compute_ms": local_compute_ms(rows),
        },
    ))
    return rows


def local_compute_ms(rows: list[CallLog]) -> float:
    """Wall time of stages that ran on this machine (the cross-encoder) rather than an API."""
    return sum(row.latency_ms for row in rows if row.prob_method == "local")


def _label(pipeline: PipelineConfig, size: str) -> str:
    return "routed" if pipeline.route else size


def _open_logger(pipeline: str, label: str, settings: Settings,
                 prefix: str = "c_") -> tuple[JsonlLogger, set[str]]:
    existing = sorted(
        path for path in settings.runs_dir.glob(f"{prefix}{pipeline}-{label}-*")
        if (path / "calls.jsonl").exists()
    )
    logger = (
        JsonlLogger(existing[-1].name, settings) if existing
        else JsonlLogger(new_run_id(f"{prefix}{pipeline}", label), settings)
    )
    done = {row.example_id for row in logger.read() if row.role == "trace"}
    return logger, done


async def _run_pipeline(
    pipeline: PipelineConfig,
    size: str,
    examples: list[QAExample],
    deps: StageDeps,
    memo: Memo,
    budget: Budget,
    settings: Settings,
    prefix: str = "c_",
) -> str:
    label = _label(pipeline, size)
    logger, done = _open_logger(pipeline.name, label, settings, prefix)
    pending = [example for example in examples if example.example_id not in done]
    if not pending:
        print(f"{pipeline.name} {label}: already complete ({len(done)} queries)", flush=True)
        return logger.path.parent.name

    deps.run_id = logger.path.parent.name
    deps.variant = pipeline.name
    estimate = project_plan(
        pending, [pipeline.name], ["large"] if pipeline.route else [size], deps.cfg,
    )
    projected = max(estimate.new_spend_usd, estimate.rows[0].cost_usd if estimate.rows else 0.0)
    print(f"{pipeline.name} {label}: {len(pending)} queries, projection ${projected:.3f}", flush=True)

    fresh: list[CallLog] = []
    batch = int(deps.cfg["concurrency"])
    for start in range(0, len(pending), batch):
        chunk = pending[start:start + batch]
        results = await asyncio.gather(*(
            run_query(example, pipeline, size, deps, memo) for example in chunk
        ))
        for query_rows in results:
            for row in query_rows:
                logger.write(row)
                if not row.cached:
                    fresh.append(row)
        budget.guard(fresh, projected)
    print(f"{pipeline.name} {label}: spent ${budget.spent:.3f} so far", flush=True)
    return logger.path.parent.name


def open_deps(cfg: dict) -> dict:
    """StageDeps fields for the open decision model, pinned to one provider without fallback."""
    entry = cfg.get("open_decision") or {}
    if not entry:
        return {}
    extra = None
    if entry.get("provider"):
        extra = {"provider": {"order": [entry["provider"]], "allow_fallbacks": False}}
    return {"open_model": entry["id"], "open_extra": extra}


def suite_config(dataset: str, settings: Settings | None = None) -> dict:
    """Block C config with the dev-chosen values for one expansion dataset."""
    settings = settings or get_settings()
    cfg = copy.deepcopy(block_c_config())
    path = calibration_path(dataset, settings)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing; run `jevbench c calibrate-suite {dataset}` first")
    chosen = json.loads(path.read_text())["chosen"]
    cfg["context_top_k"]["reranked"] = int(chosen["top_k"])
    cfg["thresholds"] = {
        "filter": float(chosen["filter"]),
        "abstain": float(chosen["abstain"]),
        "route_large": float(chosen["route_large"]),
    }
    cfg["filter_prompt"] = chosen.get("filter_prompt", "standard")
    cfg["route_question"] = chosen["route_question"]
    cfg["rerank"] = {"combine": chosen["combine"]}
    cfg["budget_usd"] = float(cfg["expansion"]["budget_usd"])
    return cfg


async def run_block_c(
    pipelines: list[str] | None = None,
    generator: str = "both",
    settings: Settings | None = None,
    dataset: str | None = None,
    abstain_threshold: float | None = None,
    tag: str = "",
    filter_threshold: float | None = None,
) -> list[str]:
    """`dataset` None runs the original 125-question set; otherwise one expansion test set.

    `abstain_threshold` and `filter_threshold` replace the configured ones; `tag` puts the
    logs under `<prefix><tag>_P*` so a rerun with other settings keeps the earlier logs intact.
    """
    settings = settings or get_settings()
    if dataset is None:
        cfg, prefix, budget_prefix = block_c_config(), "c_", "c_"
        examples = load_block_c_examples(cfg)
    else:
        cfg = suite_config(dataset, settings)
        budget_prefix = str(cfg["expansion"]["budget_prefix"])
        prefix = f"{budget_prefix}{dataset}_"
        examples = suite_examples(dataset, "test", cfg)
    if abstain_threshold is not None:
        cfg["thresholds"]["abstain"] = float(abstain_threshold)
    if filter_threshold is not None:
        cfg["thresholds"]["filter"] = float(filter_threshold)
    if tag:
        prefix = f"{prefix}{tag}_"
    if generator not in ("small", "large", "both"):
        raise ValueError(f"generator must be small, large or both, not {generator!r}")
    matrix = build_pipelines(int(cfg["context_top_k"]["baseline"]), int(cfg["context_top_k"]["reranked"]))
    names = pipelines or list(CORE)
    unknown = [name for name in names if name not in matrix]
    if unknown:
        raise ValueError(f"unknown pipelines: {', '.join(unknown)}")
    sizes = ["small", "large"] if generator == "both" else [generator]

    budget = Budget(
        cap_usd=float(cfg["budget_usd"]), settings=settings, prefix=budget_prefix, count_cached=False,
    )
    plan = project_plan(examples, names, sizes, cfg)
    additional = max(0.0, plan.new_spend_usd - budget.spent) if budget.spent else plan.new_spend_usd
    budget.check(additional)
    print(
        f"block C projection: ${plan.new_spend_usd:.2f} new API spend "
        f"(${plan.attributed_usd:.2f} attributed), ${budget.spent:.2f} already logged",
        flush=True,
    )

    cross = CrossEncoderScorer() if any(matrix[name].reranker == "cross" for name in names) else None
    memo = Memo()
    run_ids: list[str] = []
    routed = False
    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        deps = StageDeps(
            jev=JevRunner(jev, concurrency=int(cfg["concurrency"])),
            llm=LLMRunner(chat, concurrency=int(cfg["concurrency"])),
            cross=cross, cfg=cfg, jev_model=cfg["jev"]["id"],
            decision_llm=cfg["decision_llm"], judge_llm=cfg["judge_llm"],
            run_id="", variant="",
            **open_deps(cfg),
        )
        for size in sizes:
            for name in names:
                pipeline = matrix[name]
                if pipeline.route:
                    if routed:
                        continue
                    routed = True
                run_ids.append(await _run_pipeline(
                    pipeline, size, examples, deps, memo, budget, settings, prefix,
                ))
    return run_ids

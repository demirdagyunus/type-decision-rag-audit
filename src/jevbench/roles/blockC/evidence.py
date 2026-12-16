"""Controlled test of the evidence-loss explanation for Block C's quality drop.

Every condition answers the same questions from the same Jev scores; only the context
changes. Conditions cross top-k, the filter threshold and the filter prompt (standard
or bridge-aware). Each condition is paired with a gold-reinserted copy that adds back
the supporting passages it dropped. If quality loss comes from removing evidence, the
reinserted copy should recover most of the gap to the full-context baseline; if it
comes from something else (distractors, ordering, the generator), it will not.

Jev's sufficiency probability is recorded for every context, so the experiment also
shows how much false abstention follows from the same evidence loss.
"""

import asyncio
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.data.types import QAExample
from jevbench.engine.budget import Budget, block_c_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.metrics.bootstrap import paired_difference_ci
from jevbench.roles.blockC.calibrate import calibration_path
from jevbench.roles.blockC.conditions import (
    Condition,
    Generations,
    ScoredQuestion,
    context_for,
    gold_recall,
    score_question,
)
from jevbench.roles.blockC.metrics import score_answer
from jevbench.roles.blockC.queries import suite_examples
from jevbench.roles.blockC.stages import StageDeps, context_tokens, hands_off, sufficiency
from jevbench.settings import Settings, get_settings

FULL = Condition(10, None, "standard")
DEFAULT_ABSTAIN = 0.4


@dataclass
class Outcome:
    question: str
    condition: str
    generator: str
    em: float
    f1: float
    all_gold: bool
    recall: float
    tokens: int
    p_sufficient: float | None


@dataclass
class ConditionSummary:
    condition: str
    generator: str
    n: int
    em: float
    f1: float
    all_gold_rate: float
    recall: float
    tokens: float
    abstain_rate: float


@dataclass
class Reinsertion:
    condition: str
    generator: str
    lost_gold: int
    em_base_lost: float
    em_gold_lost: float
    delta_lost: float
    ci_low: float
    ci_high: float
    em_full: float
    em_base: float
    em_gold: float
    explained_share: float | None
    abstain_base_lost: float
    abstain_gold_lost: float


def conditions(cfg: dict) -> list[Condition]:
    chosen = []
    for k in cfg["top_k"]:
        for cut in cfg["filter"]:
            prompts = ["standard"] if cut is None else list(cfg["prompts"])
            for prompt in prompts:
                chosen.append(Condition(int(k), None if cut is None else float(cut), prompt))
    return chosen


def large_conditions(cfg: dict) -> list[Condition]:
    return [
        Condition(int(c["top_k"]), None if c["filter"] is None else float(c["filter"]), c["prompt"])
        for c in cfg["large_conditions"]
    ]


def gold_variant(condition: Condition) -> Condition:
    return Condition(condition.top_k, condition.filter, condition.prompt, gold_added=True)


def summarise(outcomes: list[Outcome], threshold: float) -> list[ConditionSummary]:
    grouped: dict[tuple[str, str], list[Outcome]] = {}
    for outcome in outcomes:
        grouped.setdefault((outcome.condition, outcome.generator), []).append(outcome)
    rows = []
    for (condition, generator), group in grouped.items():
        n = len(group)
        rows.append(ConditionSummary(
            condition, generator, n,
            sum(o.em for o in group) / n, sum(o.f1 for o in group) / n,
            sum(o.all_gold for o in group) / n, sum(o.recall for o in group) / n,
            sum(o.tokens for o in group) / n,
            sum(hands_off(o.p_sufficient, threshold) for o in group) / n,
        ))
    return rows


def reinsertion(outcomes: list[Outcome], base: Condition, generator: str, threshold: float) -> Reinsertion | None:
    """Paired effect of adding back the lost gold, on the questions that lost some."""
    def by_question(name: str) -> dict[str, Outcome]:
        return {o.question: o for o in outcomes if o.condition == name and o.generator == generator}

    plain, gold, full = by_question(base.name), by_question(gold_variant(base).name), by_question(FULL.name)
    shared = sorted(set(plain) & set(gold) & set(full))
    if not shared:
        return None
    lost = [q for q in shared if not plain[q].all_gold]
    base_em = sum(plain[q].em for q in shared) / len(shared)
    gold_em = sum(gold[q].em for q in shared) / len(shared)
    full_em = sum(full[q].em for q in shared) / len(shared)
    gap = full_em - base_em
    interval = paired_difference_ci([gold[q].em for q in lost], [plain[q].em for q in lost]) if lost else None

    def mean(values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    return Reinsertion(
        condition=base.name, generator=generator, lost_gold=len(lost),
        em_base_lost=mean([plain[q].em for q in lost]), em_gold_lost=mean([gold[q].em for q in lost]),
        delta_lost=interval.mean if interval else 0.0,
        ci_low=interval.low if interval else 0.0, ci_high=interval.high if interval else 0.0,
        em_full=full_em, em_base=base_em, em_gold=gold_em,
        explained_share=(gold_em - base_em) / gap if gap > 0 else None,
        abstain_base_lost=mean([float(hands_off(plain[q].p_sufficient, threshold)) for q in lost]),
        abstain_gold_lost=mean([float(hands_off(gold[q].p_sufficient, threshold)) for q in lost]),
    )


def _abstain_threshold(dataset: str, settings: Settings) -> float:
    path = calibration_path(dataset, settings)
    if path.exists():
        return float(json.loads(path.read_text())["chosen"]["abstain"])
    return DEFAULT_ABSTAIN


async def _evaluate(scored: ScoredQuestion, condition: Condition, model: str, generator: str,
                    generations: Generations, sufficient: dict, deps: StageDeps,
                    log: list[CallLog]) -> Outcome:
    example = scored.example
    context = context_for(scored, condition)
    key = (example.example_id, tuple(p.doc_id for p in context))
    if key not in sufficient:
        sufficient[key] = asyncio.ensure_future(sufficiency(example, context, "jev", deps))
        prob, rows = await sufficient[key]
        log.extend(rows)
    else:
        prob, _ = await sufficient[key]
    answer, rows = await generations.answer(example, context, model)
    log.extend(rows)
    em, f1 = score_answer(answer, example.answers, answerable=True, abstained=False)
    recall, complete = gold_recall(example, context)
    return Outcome(example.example_id, condition.name, generator, em, f1, complete, recall,
                   context_tokens(context), prob)


async def run_evidence(dataset: str, settings: Settings | None = None) -> Path:
    base_cfg = block_c_config()
    cfg = base_cfg["evidence"]
    settings = settings or get_settings()
    examples: list[QAExample] = [ex for ex in suite_examples(dataset, "test", base_cfg) if ex.answerable]
    threshold = _abstain_threshold(dataset, settings)
    prefix = str(cfg["budget_prefix"])
    budget = Budget(cap_usd=float(cfg["budget_usd"]), settings=settings, prefix=prefix, count_cached=False)
    budget.check(0.0)
    logger = JsonlLogger(new_run_id(f"{prefix}{dataset}", "test"), settings)
    small, large = base_cfg["generators"]["small"], base_cfg["generators"]["large"]
    small_conditions = conditions(cfg)
    small_plan = small_conditions + [gold_variant(c) for c in small_conditions if c != FULL]
    large_plan = large_conditions(cfg)
    large_plan = large_plan + [gold_variant(c) for c in large_plan if c != FULL]
    large_ids = {ex.example_id for ex in examples[: int(cfg["large_questions"])]}

    outcomes: list[Outcome] = []
    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        deps = StageDeps(
            jev=JevRunner(jev, concurrency=int(base_cfg["concurrency"])),
            llm=LLMRunner(chat, concurrency=int(base_cfg["concurrency"])),
            cross=None, cfg=base_cfg, jev_model=base_cfg["jev"]["id"],
            decision_llm=base_cfg["decision_llm"], judge_llm=base_cfg["judge_llm"],
            run_id=logger.path.parent.name, variant="evidence",
        )
        generations = Generations(deps)
        sufficient: dict = {}
        batch = int(base_cfg["concurrency"])
        for start in range(0, len(examples), batch):
            chunk = examples[start:start + batch]
            scored_rows = await asyncio.gather(*(score_question(ex, deps) for ex in chunk))
            log: list[CallLog] = [row for _, rows in scored_rows for row in rows]
            jobs = []
            for scored, _ in scored_rows:
                for condition in small_plan:
                    jobs.append(_evaluate(scored, condition, small, "small", generations, sufficient, deps, log))
                if scored.example.example_id in large_ids:
                    for condition in large_plan:
                        jobs.append(
                            _evaluate(scored, condition, large, "large", generations, sufficient, deps, log)
                        )
            outcomes.extend(await asyncio.gather(*jobs))
            for row in log:
                logger.write(row)
            spent = sum(row.cost_usd for row in logger.read() if not row.cached)
            print(f"evidence {dataset}: {start + len(chunk)}/{len(examples)} questions, ${spent:.3f}", flush=True)
            budget.check(0.0)

    summaries = summarise(outcomes, threshold)
    reinsertions = [
        result
        for generator, plan in (("small", small_conditions), ("large", large_conditions(cfg)))
        for condition in plan if condition != FULL
        if (result := reinsertion(outcomes, condition, generator, threshold)) is not None
    ]
    out = settings.results_dir / "blockC"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": dataset,
        "run_id": logger.path.parent.name,
        "questions": len(examples),
        "large_questions": len(large_ids),
        "abstain_threshold": threshold,
        "summaries": [asdict(s) for s in summaries],
        "reinsertion": [asdict(r) for r in reinsertions],
        "outcomes": [asdict(o) for o in outcomes],
    }
    (out / f"evidence_{dataset}.json").write_text(json.dumps(payload, indent=2))
    path = out / f"evidence_{dataset}.md"
    path.write_text(_markdown(payload))
    return path


def _pct(value: float | None) -> str:
    return "—" if value is None else f"{value:.0%}"


def _markdown(payload: dict) -> str:
    lines = [
        f"# Evidence-loss experiment — {payload['dataset']}",
        "",
        f"{payload['questions']} answerable test questions with G-small in every condition; the first "
        f"{payload['large_questions']} also with G-large in the listed conditions. Same Jev scores everywhere: "
        "rerank by relevance, filter by P(needed) under the standard or bridge-aware prompt. `+gold` adds back "
        "the supporting passages the condition dropped. Abstention is Jev's P(sufficient) below "
        f"{payload['abstain_threshold']:g} (the dev-chosen threshold) and is reported, not applied, so EM is "
        "always the generator's answer.",
        "",
        "## Conditions",
        "",
        "| generator | condition | n | EM | F1 | all gold kept | gold recall | ctx tokens | would abstain |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    order = {name: index for index, name in enumerate(
        sorted({s["condition"] for s in payload["summaries"]}, key=lambda n: (n.endswith("+gold"), n)))}
    for s in sorted(payload["summaries"], key=lambda s: (s["generator"], order[s["condition"]])):
        lines.append(
            f"| {s['generator']} | {s['condition']} | {s['n']} | {s['em']:.3f} | {s['f1']:.3f} | "
            f"{s['all_gold_rate']:.1%} | {s['recall']:.3f} | {s['tokens']:.0f} | {s['abstain_rate']:.1%} |"
        )
    lines += [
        "",
        "## Gold reinsertion",
        "",
        "`lost` is the number of questions where the condition dropped at least one supporting passage. "
        "The paired Δ and its 95% bootstrap CI are on those questions. `explained` is the share of the EM gap "
        "to full context (k10, no filter) that reinsertion closes over all questions.",
        "",
        "| generator | condition | lost | EM lost→+gold | Δ (95% CI) | EM full / cond / +gold | explained | "
        "abstain on lost →+gold |",
        "|---|---|---:|---|---|---|---:|---|",
    ]
    for r in payload["reinsertion"]:
        lines.append(
            f"| {r['generator']} | {r['condition']} | {r['lost_gold']} | {r['em_base_lost']:.3f}→"
            f"{r['em_gold_lost']:.3f} | {r['delta_lost']:+.3f} ({r['ci_low']:+.3f}, {r['ci_high']:+.3f}) | "
            f"{r['em_full']:.3f} / {r['em_base']:.3f} / {r['em_gold']:.3f} | {_pct(r['explained_share'])} | "
            f"{r['abstain_base_lost']:.0%}→{r['abstain_gold_lost']:.0%} |"
        )
    lines.append("")
    return "\n".join(lines)

"""Pick the Block C rerank combine rule and routing threshold on the A2 dev split.

The test questions are never touched. Two choices come out of here:

  rerank.combine     relevance, max or mean: how P(bridge) joins the relevance score,
                     chosen by how often every supporting passage lands in the top k.
  route_question     tier (GENERATOR_TIER with context) or multi_hop (QUERY_TYPE),
  route_large        and the P(large) threshold, chosen on the cost/quality trade-off
                     with both generators answering every dev question.
"""

import asyncio
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.data.sampling import _sample
from jevbench.data.types import Passage, QAExample
from jevbench.engine.budget import Budget, block_c_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.a1_rerank.questions import BRIDGE_SPEC
from jevbench.roles.a1_rerank.questions import SPEC as RERANK_SPEC
from jevbench.roles.a2_filter.run import load_split
from jevbench.roles.blockC.conditions import Condition, Generations, context_for, gold_recall, score_question
from jevbench.roles.blockC.metrics import EM_BAND, score_answer
from jevbench.roles.blockC.queries import suite_examples
from jevbench.roles.blockC.stages import (
    ROUTE_QUESTIONS,
    StageDeps,
    _rows,
    combine_rerank_scores,
    context_tokens,
    filter_passages,
    generate,
    hands_off,
    large_probability,
    rerank_items,
    route_item,
    sufficiency,
    tier_for,
)
from jevbench.settings import Settings, get_settings

COMBINE_RULES = ("relevance", "max", "mean")
THRESHOLDS = tuple(round(0.05 * step, 2) for step in range(21))


@dataclass
class RuleScore:
    rule: str
    mean_recall: float
    all_gold_rate: float


@dataclass
class RoutePoint:
    question: str
    threshold: float
    em: float
    large_share: float


@dataclass
class DevQuestion:
    example_id: str
    p_large: dict[str, float | None]
    em_small: float
    em_large: float


def rule_scores(ranked: dict[str, list[tuple[float, bool]]], top_k: int, rule: str) -> RuleScore:
    """`ranked` maps a question to (score, is_gold) per passage, already scored by `rule`."""
    recalls, complete = [], 0
    for pairs in ranked.values():
        gold = sum(is_gold for _, is_gold in pairs)
        if not gold:
            continue
        head = sorted(pairs, key=lambda pair: pair[0], reverse=True)[:top_k]
        hit = sum(is_gold for _, is_gold in head)
        recalls.append(hit / gold)
        complete += hit == gold
    count = len(recalls) or 1
    return RuleScore(rule, sum(recalls) / count, complete / count)


def best_rule(scores: list[RuleScore]) -> RuleScore:
    """Highest all-gold rate, then mean recall. Ties keep the cheaper rule (relevance first)."""
    order = {rule: index for index, rule in enumerate(COMBINE_RULES)}
    return max(scores, key=lambda s: (round(s.all_gold_rate, 6), round(s.mean_recall, 6), -order[s.rule]))


def route_points(questions: list[DevQuestion], route_question: str) -> list[RoutePoint]:
    points = []
    for threshold in THRESHOLDS:
        tiers = [tier_for(q.p_large.get(route_question), threshold) for q in questions]
        em = sum(q.em_large if tier == "large" else q.em_small for q, tier in zip(questions, tiers, strict=True))
        count = len(questions) or 1
        points.append(RoutePoint(route_question, threshold, em / count, tiers.count("large") / count))
    return points


def best_route(points: list[RoutePoint], large_em: float) -> RoutePoint:
    """The smallest large share whose EM stays within EM_BAND of all-large; else the best EM."""
    within = [point for point in points if point.em >= large_em - EM_BAND]
    if within:
        return min(within, key=lambda p: (p.large_share, -p.em, -p.threshold))
    return max(points, key=lambda p: (p.em, -p.large_share))


def dev_examples(cfg: dict) -> list[QAExample]:
    calibration = cfg["calibration"]
    return _sample(load_split("dev"), int(calibration["questions"]), int(cfg["seed"]))


async def _rerank_both(example: QAExample, deps: StageDeps) -> tuple[list, list, list[CallLog]]:
    items = rerank_items(example)
    relevance = await deps.jev.run(RERANK_SPEC, items, deps.jev_model)
    bridge = await deps.jev.run(BRIDGE_SPEC, items, deps.jev_model)
    rows = _rows(deps, relevance, items, RERANK_SPEC, "rerank")
    rows += _rows(deps, bridge, items, BRIDGE_SPEC, "rerank_bridge")
    return relevance, bridge, rows


def _top(example: QAExample, relevance: list, bridge: list, rule: str, top_k: int) -> list[Passage]:
    scored = [
        (combine_rerank_scores(rel, br, rule), passage)
        for rel, br, passage in zip(relevance, bridge, example.passages, strict=True)
    ]
    return [passage for _, passage in sorted(scored, key=lambda pair: pair[0], reverse=True)[:top_k]]


async def run_calibration(settings: Settings | None = None) -> Path:
    cfg = block_c_config()
    settings = settings or get_settings()
    examples = dev_examples(cfg)
    top_k = int(cfg["context_top_k"]["reranked"])
    budget = Budget(cap_usd=float(cfg["budget_usd"]), settings=settings, prefix="c_", count_cached=False)
    projected = float(cfg["calibration"]["projected_usd"])
    budget.check(projected)
    logger = JsonlLogger(new_run_id("c_calib", "dev"), settings)

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        deps = StageDeps(
            jev=JevRunner(jev, concurrency=int(cfg["concurrency"])),
            llm=LLMRunner(chat, concurrency=int(cfg["concurrency"])),
            cross=None, cfg=cfg, jev_model=cfg["jev"]["id"],
            decision_llm=cfg["decision_llm"], judge_llm=cfg["judge_llm"],
            run_id=logger.path.parent.name, variant="calibration",
        )

        reranked = {}
        for example in examples:
            relevance, bridge, rows = await _rerank_both(example, deps)
            reranked[example.example_id] = (relevance, bridge)
            for row in rows:
                logger.write(row)

        rule_table = []
        for rule in COMBINE_RULES:
            ranked = {
                ex.example_id: [
                    (combine_rerank_scores(rel, br, rule), passage.doc_id in ex.supporting_ids)
                    for rel, br, passage in zip(*reranked[ex.example_id], ex.passages, strict=True)
                ]
                for ex in examples
            }
            rule_table.append(rule_scores(ranked, top_k, rule))
        rule = best_rule(rule_table)

        dev_questions: list[DevQuestion] = []
        for example in examples:
            head = _top(example, *reranked[example.example_id], rule.rule, top_k)
            context, rows = await filter_passages(example, head, "jev", deps)
            p_large: dict[str, float | None] = {}
            for name, (spec, large_label) in ROUTE_QUESTIONS.items():
                item = route_item(example, context, name)
                decision = (await deps.jev.run(spec, [item], deps.jev_model))[0]
                p_large[name] = large_probability(decision, large_label)
                rows += _rows(deps, [decision], [item], spec, f"route_{name}")
            answers = {}
            for size in ("small", "large"):
                answer, gen_rows = await generate(example, context, cfg["generators"][size], deps)
                answers[size] = score_answer(answer, example.answers, answerable=True, abstained=False)[0]
                rows += gen_rows
            for row in rows:
                logger.write(row)
            budget.guard([row for row in logger.read() if not row.cached], projected)
            dev_questions.append(DevQuestion(example.example_id, p_large, answers["small"], answers["large"]))

    count = len(dev_questions) or 1
    em_small = sum(q.em_small for q in dev_questions) / count
    em_large = sum(q.em_large for q in dev_questions) / count
    sweeps = {name: route_points(dev_questions, name) for name in ROUTE_QUESTIONS}
    choices = {name: best_route(points, em_large) for name, points in sweeps.items()}
    chosen = min(choices.values(), key=lambda p: (-(p.em >= em_large - EM_BAND), p.large_share, -p.em))

    out = settings.results_dir / "blockC"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "run_id": logger.path.parent.name,
        "questions": len(dev_questions),
        "top_k": top_k,
        "rules": [asdict(score) for score in rule_table],
        "chosen_rule": rule.rule,
        "em_small": em_small,
        "em_large": em_large,
        "route_sweeps": {name: [asdict(p) for p in points] for name, points in sweeps.items()},
        "chosen_route": asdict(chosen),
        "dev_questions": [asdict(q) for q in dev_questions],
    }
    (out / "calibration.json").write_text(json.dumps(payload, indent=2))
    path = out / "calibration.md"
    path.write_text(_markdown(payload))
    return path


def calibration_path(dataset: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.results_dir / "blockC" / f"calibration_{dataset}.json"


@dataclass
class GridPoint:
    top_k: int
    filter: float
    em: float
    f1: float
    all_gold_rate: float
    context_tokens: float
    prompt: str = "standard"


@dataclass
class AbstainPoint:
    threshold: float
    true_abstention: float
    false_abstention: float
    youden: float


def best_grid(points: list[GridPoint]) -> GridPoint:
    """Highest small-generator F1 on dev; ties go to the shorter context."""
    return max(points, key=lambda p: (round(p.f1, 6), -p.context_tokens))


def abstain_points(answerable: list[float | None], removed: list[float | None],
                   thresholds: list[float]) -> list[AbstainPoint]:
    points = []
    for threshold in thresholds:
        false_abs = sum(hands_off(p, threshold) for p in answerable) / (len(answerable) or 1)
        true_abs = sum(hands_off(p, threshold) for p in removed) / (len(removed) or 1)
        points.append(AbstainPoint(threshold, true_abs, false_abs, true_abs - false_abs))
    return points


def best_abstain(points: list[AbstainPoint]) -> AbstainPoint:
    """Largest Youden J; ties go to the lower threshold, which abstains less."""
    return max(points, key=lambda p: (round(p.youden, 6), -p.threshold))


async def run_suite_calibration(dataset: str, settings: Settings | None = None) -> Path:
    cfg = block_c_config()
    settings = settings or get_settings()
    grid = cfg["expansion"]["grid"]
    examples = suite_examples(dataset, "dev", cfg)
    answerable = [ex for ex in examples if ex.answerable]
    removed = [ex for ex in examples if not ex.answerable]
    prefix = str(cfg["expansion"]["budget_prefix"])
    budget = Budget(cap_usd=float(cfg["expansion"]["budget_usd"]), settings=settings,
                    prefix=prefix, count_cached=False)
    projected = float(cfg["expansion"]["calibration_projected_usd"])
    budget.check(projected)
    logger = JsonlLogger(new_run_id(f"{prefix}calib-{dataset}", "dev"), settings)

    def log(rows: list[CallLog]) -> None:
        for row in rows:
            logger.write(row)

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        deps = StageDeps(
            jev=JevRunner(jev, concurrency=int(cfg["concurrency"])),
            llm=LLMRunner(chat, concurrency=int(cfg["concurrency"])),
            cross=None, cfg=cfg, jev_model=cfg["jev"]["id"],
            decision_llm=cfg["decision_llm"], judge_llm=cfg["judge_llm"],
            run_id=logger.path.parent.name, variant="calibration",
        )
        prompts = tuple(grid.get("prompts", ["standard"]))
        scored_rows = await asyncio.gather(*(score_question(ex, deps, prompts) for ex in examples))
        scored = {s.example.example_id: s for s, _ in scored_rows}
        for _, rows in scored_rows:
            log(rows)

        rule_table = []
        for rule in COMBINE_RULES:
            per_k = []
            for k in (5, 8):
                pairs = {
                    ex.example_id: [
                        (combine_rerank_scores(rel, br, rule), passage.doc_id in ex.supporting_ids)
                        for rel, br, passage in zip(scored[ex.example_id].relevance,
                                                    scored[ex.example_id].bridge, ex.passages, strict=True)
                    ]
                    for ex in answerable
                }
                per_k.append(rule_scores(pairs, k, rule))
            rule_table.append(RuleScore(rule, sum(s.mean_recall for s in per_k) / 2,
                                        sum(s.all_gold_rate for s in per_k) / 2))
        rule = best_rule(rule_table).rule

        generations = Generations(deps)
        small, large = cfg["generators"]["small"], cfg["generators"]["large"]
        grid_points = []
        grid_cells = [(int(k), float(cut), prompt) for prompt in prompts
                      for k in grid["top_k"] for cut in grid["filter"]]
        for k, cut, prompt in grid_cells:
                condition = Condition(k, cut, prompt)
                contexts = {
                    ex.example_id: context_for(scored[ex.example_id], condition, rule) for ex in answerable
                }
                answers = await asyncio.gather(*(
                    generations.answer(ex, contexts[ex.example_id], small) for ex in answerable
                ))
                ems, f1s = [], []
                for ex, (answer, rows) in zip(answerable, answers, strict=True):
                    log(rows)
                    em, f1 = score_answer(answer, ex.answers, answerable=True, abstained=False)
                    ems.append(em)
                    f1s.append(f1)
                recalls = [gold_recall(ex, contexts[ex.example_id])[1] for ex in answerable]
                tokens = [context_tokens(contexts[ex.example_id]) for ex in answerable]
                count = len(answerable) or 1
                grid_points.append(GridPoint(k, cut, sum(ems) / count, sum(f1s) / count,
                                             sum(recalls) / count, sum(tokens) / count, prompt))
                budget.guard([row for row in logger.read() if not row.cached], projected)
        chosen_grid = best_grid(grid_points)
        condition = Condition(chosen_grid.top_k, chosen_grid.filter, chosen_grid.prompt)
        contexts = {ex.example_id: context_for(scored[ex.example_id], condition, rule) for ex in examples}

        sufficiency_rows = await asyncio.gather(*(
            sufficiency(ex, contexts[ex.example_id], "jev", deps) for ex in examples
        ))
        probs = {}
        for ex, (prob, rows) in zip(examples, sufficiency_rows, strict=True):
            probs[ex.example_id] = prob
            log(rows)
        abstain_table = abstain_points(
            [probs[ex.example_id] for ex in answerable], [probs[ex.example_id] for ex in removed],
            [float(t) for t in grid["abstain"]],
        )
        chosen_abstain = best_abstain(abstain_table)

        dev_questions = []
        for ex in answerable:
            context = contexts[ex.example_id]
            p_large: dict[str, float | None] = {}
            for name, (spec, large_label) in ROUTE_QUESTIONS.items():
                item = route_item(ex, context, name)
                decision = (await deps.jev.run(spec, [item], deps.jev_model))[0]
                p_large[name] = large_probability(decision, large_label)
                log(_rows(deps, [decision], [item], spec, f"route_{name}"))
            scores = {}
            for size, model in (("small", small), ("large", large)):
                answer, rows = await generations.answer(ex, context, model)
                log(rows)
                scores[size] = score_answer(answer, ex.answers, answerable=True, abstained=False)[0]
            dev_questions.append(DevQuestion(ex.example_id, p_large, scores["small"], scores["large"]))
        budget.guard([row for row in logger.read() if not row.cached], projected)

    count = len(dev_questions) or 1
    em_large = sum(q.em_large for q in dev_questions) / count
    sweeps = {name: route_points(dev_questions, name) for name in ROUTE_QUESTIONS}
    route_choice = min(
        (best_route(points, em_large) for points in sweeps.values()),
        key=lambda p: (-(p.em >= em_large - EM_BAND), p.large_share, -p.em),
    )
    payload = {
        "dataset": dataset,
        "run_id": logger.path.parent.name,
        "dev_answerable": len(answerable),
        "dev_removed": len(removed),
        "rules": [asdict(s) for s in rule_table],
        "grid": [asdict(p) for p in grid_points],
        "abstain": [asdict(p) for p in abstain_table],
        "em_small": sum(q.em_small for q in dev_questions) / count,
        "em_large": em_large,
        "route_sweeps": {name: [asdict(p) for p in points] for name, points in sweeps.items()},
        "chosen": {
            "combine": rule,
            "top_k": chosen_grid.top_k,
            "filter": chosen_grid.filter,
            "filter_prompt": chosen_grid.prompt,
            "abstain": chosen_abstain.threshold,
            "route_question": route_choice.question,
            "route_large": route_choice.threshold,
        },
    }
    path = calibration_path(dataset, settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))
    markdown = path.with_suffix(".md")
    markdown.write_text(_suite_markdown(payload))
    return markdown


def _suite_markdown(payload: dict) -> str:
    chosen = payload["chosen"]
    lines = [
        f"# Block C dev calibration — {payload['dataset']}",
        "",
        f"{payload['dev_answerable']} answerable and {payload['dev_removed']} gold-removed dev questions. "
        "No test question is used. Generator for the grid: G-small.",
        "",
        "## Rerank rule (mean of top-5 and top-8)",
        "",
        "| rule | mean supporting recall | all supporting kept |",
        "|---|---:|---:|",
        *[f"| {s['rule']} | {s['mean_recall']:.3f} | {s['all_gold_rate']:.1%} |" for s in payload["rules"]],
        "",
        "## Filter prompt × top-k × filter (G-small)",
        "",
        "| prompt | top-k | filter | EM | F1 | all supporting kept | ctx tokens |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[f"| {p.get('prompt', 'standard')} | {p['top_k']} | {p['filter']:g} | {p['em']:.3f} | {p['f1']:.3f} | "
          f"{p['all_gold_rate']:.1%} | {p['context_tokens']:.0f} |" for p in payload["grid"]],
        "",
        "## Abstention threshold (Youden J = true abstention − false abstention)",
        "",
        "| threshold | true abstention | false abstention | J |",
        "|---:|---:|---:|---:|",
        *[f"| {p['threshold']:g} | {p['true_abstention']:.1%} | {p['false_abstention']:.1%} | "
          f"{p['youden']:.3f} |" for p in payload["abstain"]],
        "",
        f"## Routing (G-small EM {payload['em_small']:.3f}, G-large EM {payload['em_large']:.3f})",
        "",
        "| question | threshold | EM | share to large |",
        "|---|---:|---:|---:|",
    ]
    for name, points in payload["route_sweeps"].items():
        for point in points:
            if round(point["threshold"] * 20) % 2 == 0:
                lines.append(f"| {name} | {point['threshold']:.2f} | {point['em']:.3f} | "
                             f"{point['large_share']:.1%} |")
    lines += [
        "",
        f"**Chosen:** rule {chosen['combine']}, top-{chosen['top_k']}, filter {chosen['filter']:g} "
        f"({chosen.get('filter_prompt', 'standard')} prompt), "
        f"abstain below {chosen['abstain']:g}, route `{chosen['route_question']}` at "
        f"P(large) ≥ {chosen['route_large']:.2f}.",
        "",
    ]
    return "\n".join(lines)


def _markdown(payload: dict) -> str:
    lines = [
        "# Block C — dev calibration",
        "",
        f"{payload['questions']} answerable HotpotQA questions from the A2 dev split; the Block C "
        f"test questions are not used. Context size is top-{payload['top_k']}.",
        "",
        "## Rerank combine rule",
        "",
        "| rule | mean supporting recall | all supporting passages kept |",
        "|---|---:|---:|",
    ]
    for score in payload["rules"]:
        lines.append(f"| {score['rule']} | {score['mean_recall']:.3f} | {score['all_gold_rate']:.1%} |")
    lines += [
        "",
        f"Chosen: **{payload['chosen_rule']}**.",
        "",
        "## Routing threshold on P(large)",
        "",
        f"G-small EM {payload['em_small']:.3f}, G-large EM {payload['em_large']:.3f}. A point qualifies "
        f"when its EM is within {EM_BAND:.2f} of all-large; the qualifying point with the smallest "
        "large share wins.",
        "",
        "| question | threshold | EM | share to large |",
        "|---|---:|---:|---:|",
    ]
    for name, points in payload["route_sweeps"].items():
        for point in points:
            if 0.1 <= point["threshold"] <= 0.6 or point["threshold"] in (0.0, 1.0):
                lines.append(
                    f"| {name} | {point['threshold']:.2f} | {point['em']:.3f} | {point['large_share']:.1%} |"
                )
    chosen = payload["chosen_route"]
    lines += [
        "",
        f"Chosen: **{chosen['question']}** at P(large) ≥ {chosen['threshold']:.2f} "
        f"(EM {chosen['em']:.3f}, {chosen['large_share']:.1%} to large).",
        "",
    ]
    return "\n".join(lines)

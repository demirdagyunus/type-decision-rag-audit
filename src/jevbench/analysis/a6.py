"""A6 report: the frontier judge against Jev on the same items.

Jev's judgments come from the Block A logs (A2 for relevance, A1 TREC-COVID for graded
relevance, A5 for faithfulness), so only the frontier side is new spend. A5 is
claim-level; a response's Jev score is its least-supported claim. Frontier cost per
item includes every self-consistency sample, not only the first call.
"""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.metrics.agreement import auroc, cohens_kappa, spearman
from jevbench.settings import Settings, get_settings

JEV_MODEL = "typesafe/jev-1.14"
JEV_SOURCES = {
    "relevance": "a2_filter-test-*",
    "graded": "a1_rerank-trec-covid-bm25-test-*",
    "faithfulness": "a5_groundedness-test-*",
}
# The frontier judge answers 0–3. Binary gold is "relevant" / "faithful". Jev's graded
# score is the A1 level index (0–3); its other two are probabilities.
FRONTIER_POSITIVE_AT = 2.0
JEV_POSITIVE_AT = {"relevance": 0.5, "graded": 2.0, "faithfulness": 0.5}


@dataclass
class JudgeRow:
    task: str
    judge: str
    items: int
    spearman: float | None
    auroc: float | None
    kappa: float | None
    cost_per_item: float


def _rows(pattern: str, settings: Settings) -> list[CallLog]:
    runs = sorted(path.parent.name for path in settings.runs_dir.glob(f"{pattern}/calls.jsonl"))
    if not runs:
        return []
    return [row for row in JsonlLogger(runs[-1], settings).read() if not row.warmup]


def frontier_cost(row: CallLog) -> float:
    return float(row.meta.get("m2_cost_usd") or row.cost_usd)


def jev_scores(task: str, rows: list[CallLog]) -> tuple[dict[str, float], dict[str, float]]:
    """Per frontier item id: Jev's score and Jev's cost."""
    scores: dict[str, float] = {}
    costs: dict[str, float] = defaultdict(float)
    if task == "faithfulness":
        claims: dict[str, list[float]] = defaultdict(list)
        for row in rows:
            answer = str(row.meta.get("answer_id") or "")
            prob = row.meta.get("positive_prob")
            claims[answer].append(float(prob) if row.valid_output and prob is not None else 0.0)
            costs[answer] += row.cost_usd
        scores = {answer: min(values) for answer, values in claims.items() if values}
        return scores, dict(costs)
    per_group: dict[str, int] = defaultdict(int)
    for row in rows:
        per_group[str(row.meta.get("query_id") or row.example_id)] += 1
    group_cost: dict[str, float] = defaultdict(float)
    for row in rows:
        group_cost[str(row.meta.get("query_id") or row.example_id)] += row.cost_usd
    for row in rows:
        value = row.meta.get("positive_prob") if task == "relevance" else row.meta.get("score")
        if row.valid_output and value is not None:
            scores[row.example_id] = float(value)
        group = str(row.meta.get("query_id") or row.example_id)
        costs[row.example_id] = group_cost[group] / per_group[group]
    return scores, dict(costs)


def _gold(task: str, row: CallLog) -> float:
    if task == "faithfulness":
        return 0.0 if row.meta.get("hallucinated") else 1.0
    return float(row.gold_label)


def compare(task: str, frontier: list[CallLog], jev: list[CallLog]) -> list[JudgeRow]:
    jev_score, jev_cost = jev_scores(task, jev)
    paired = [row for row in frontier if row.valid_output and row.meta.get("score") is not None
              and row.example_id in jev_score]
    if not paired:
        return []
    gold = [_gold(task, row) for row in paired]
    binary = [grade >= 1 for grade in gold]
    sides = {
        str(paired[0].model_requested): ([float(row.meta["score"]) for row in paired], FRONTIER_POSITIVE_AT,
                                         [frontier_cost(row) for row in paired]),
        JEV_MODEL: ([jev_score[row.example_id] for row in paired], JEV_POSITIVE_AT[task],
                              [jev_cost.get(row.example_id, 0.0) for row in paired]),
    }
    out = []
    for judge, (scores, cut, costs) in sides.items():
        out.append(JudgeRow(
            task=task, judge=judge, items=len(paired),
            spearman=spearman(scores, gold),
            auroc=auroc(scores, binary),
            kappa=cohens_kappa([int(b) for b in binary], [int(score >= cut) for score in scores]),
            cost_per_item=sum(costs) / len(costs),
        ))
    return out


def _fmt(value: float | None) -> str:
    return "—" if value is None else f"{value:.3f}"


def write_a6_report(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    lines = [
        "# A6 — frontier judge against Jev",
        "",
        "Same items on both sides. Jev rows are reused from Block A; the frontier judge is "
        "self-consistency (m2) on the 0–3 scale. Kappa binarises the frontier at ≥ 2 and Jev at 0.5 "
        "(graded: Jev's 0–3 level at ≥ 2). "
        "Graded relevance has 0/1/2 gold, so its AUROC treats 1 and 2 as relevant.",
        "",
        "| task | judge | items | Spearman | AUROC | kappa | $/item | Jev cost ratio |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for task, pattern in JEV_SOURCES.items():
        frontier = _rows(f"a6_judge-{task}-*", settings)
        jev = [row for row in _rows(pattern, settings) if row.model_requested == JEV_MODEL]
        rows = compare(task, frontier, jev)
        if not rows:
            lines.append(f"| {task} | — | 0 | — | — | — | — | — |")
            continue
        frontier_cost_item = rows[0].cost_per_item
        for row in rows:
            ratio = row.cost_per_item / frontier_cost_item if frontier_cost_item else None
            lines.append(
                f"| {task} | {row.judge} | {row.items} | {_fmt(row.spearman)} | {_fmt(row.auroc)} | "
                f"{_fmt(row.kappa)} | ${row.cost_per_item:.6f} | {_fmt(ratio)} |"
            )
    out = settings.results_dir / "blockA"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "a6_comparison.md"
    path.write_text("\n".join(lines) + "\n")
    return path

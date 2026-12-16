"""Block C report: pipeline matrix, where the saving comes from, and the sensitivities.

Reads the newest `runs/c_*` log per pipeline. NQ is not in the run: it needs a
Wikipedia index. The HotpotQA distractor pool is ten passages, so chunk counts
above that and a self-hosted traffic crossover are outside what these logs can say.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.engine.budget import block_c_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.metrics.bootstrap import paired_difference_ci
from jevbench.roles.blockC.cost import compute_usd, pipeline_total
from jevbench.roles.blockC.metrics import (
    PipelineSummary,
    quality_fixed_savings,
    routing_quality_loss,
    summarise,
    token_reduction,
)
from jevbench.roles.blockC.pipelines import DISPLAY
from jevbench.roles.blockC.queries import DATASETS
from jevbench.roles.blockC.run import suite_config
from jevbench.settings import Settings, get_settings

SCOPE = (
    "Questions are HotpotQA distractor items: a pool of 10 passages stands in for "
    "top-50 retrieved then cut to top-10. NQ is not included, because it needs a "
    "Wikipedia index. Chunk counts of 20 or 50, chunk length, and the API versus "
    "self-hosted crossover are not measured. Local cross-encoder time is priced from the "
    "measured wall time in the cost breakdown, separately from API spend."
)


EXPANSION_SCOPE = {
    "hotpotqa": (
        "Independent HotpotQA distractor test set: questions drawn from the A2 test split with the 100 "
        "questions of the original run removed, plus gold-removed copies as unanswerable items."
    ),
    "2wiki": (
        "2WikiMultihopQA (validation split, stratified by question type: compositional, comparison, "
        "bridge-comparison, inference), with 10-passage pools like HotpotQA, plus gold-removed copies "
        "as unanswerable items."
    ),
}


def _settings_line(cfg: dict, source: str = "`calibration.md` (A2 dev split)") -> str:
    thresholds = cfg["thresholds"]
    return (
        f"Reranked context is top-{cfg['context_top_k']['reranked']} against "
        f"top-{cfg['context_top_k']['baseline']} for P0. Rerank score: "
        f"{cfg.get('rerank', {}).get('combine', 'relevance')}. Filter ({cfg.get('filter_prompt', 'standard')} "
        f"prompt) keeps P(true) ≥ {thresholds['filter']}, "
        f"abstention hands off below P(sufficient) {thresholds['abstain']}, and P6 sends a question to "
        f"G-large when P(large) ≥ {thresholds['route_large']} on the `{cfg.get('route_question', 'tier')}` "
        f"question. These values come from {source}."
    )


def _split_run_id(run_id: str, prefix: str = "c_", tag: str = "") -> tuple[str, str] | None:
    """(pipeline, generator) from a Block C run id, or None for anything else.

    Without `tag`, only untagged runs parse (`c_P5-large-…`); a tagged rerun such as
    `c_a13_P5-large-…` is skipped. With `tag`, only `<prefix><tag>_P…` runs parse.
    """
    head = f"{prefix}{tag}_" if tag else prefix
    if not run_id.startswith(head):
        return None
    parts = run_id[len(head):].split("-", 2)
    if len(parts) != 3:
        return None
    pipeline, size, _stamp = parts
    # P0–P9, plus P3o/P4o (open decision model).
    if not pipeline.startswith("P") or not pipeline[1:].rstrip("o").isdigit():
        return None
    return pipeline, size


def _with_compute(rows: list[CallLog]) -> list[CallLog]:
    """Traces from before `compute_ms` was logged get it from the local stage rows of the same query."""
    local: dict[str, float] = {}
    for row in rows:
        if row.prob_method == "local":
            local[row.example_id] = local.get(row.example_id, 0.0) + row.latency_ms
    traces = []
    for row in rows:
        if row.role != "trace":
            continue
        if "compute_ms" not in row.meta:
            row.meta["compute_ms"] = local.get(row.example_id, 0.0)
        traces.append(row)
    return traces


def _newest_runs(settings: Settings, prefix: str, tag: str = "") -> dict[tuple[str, str], Path]:
    """The newest log per (pipeline, generator); run ids sort by their timestamp."""
    chosen: dict[tuple[str, str], Path] = {}
    for path in sorted(settings.runs_dir.glob(f"{prefix}*/calls.jsonl")):
        parsed = _split_run_id(path.parent.name, prefix, tag)
        if parsed is not None:
            chosen[parsed] = path
    return chosen


def tagged_pipelines(settings: Settings | None, prefix: str, tag: str) -> list[str]:
    """Pipelines that have at least one `<prefix><tag>_` run."""
    settings = settings or get_settings()
    return sorted({pipeline for pipeline, _size in _newest_runs(settings, prefix, tag)})


def load_traces(settings: Settings | None = None, prefix: str = "c_", tag: str = "") -> list[CallLog]:
    """The newest completed-or-partial log for each pipeline and generator size.

    With `tag`, a pipeline/generator that has a tagged rerun (for example `a13`, the
    pre-registered abstain threshold) takes that run; every other one keeps its untagged run.
    """
    settings = settings or get_settings()
    chosen = _newest_runs(settings, prefix)
    if tag:
        chosen.update(_newest_runs(settings, prefix, tag))
    rows: list[CallLog] = []
    for path in chosen.values():
        rows.extend(_with_compute(JsonlLogger(path.parent.name, settings).read()))
    return rows


def _headline(cfg: dict) -> float:
    values = [float(value) for value in cfg["cost_model"]["human_handoff_usd"]]
    return values[len(values) // 2]


def _money(value: float) -> str:
    return f"${value:.2f}" if abs(value) >= 1 else f"${value:.4f}"


def _pct(value: float | None) -> str:
    return "—" if value is None else f"{value:.1%}"


def _num(value: float | None, digits: int = 3) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _matrix(summaries: list[PipelineSummary]) -> list[str]:
    header = [
        "pipeline", "API $/1k", "with handoff $/1k", "$/correct", "EM", "F1",
        "faithful", "false abs", "true abs", "decision share", "ctx tokens",
    ]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in summaries:
        api_1k = (row.api_cost / row.queries * 1000) if row.queries else 0.0
        correct = "—" if row.cost_per_correct is None else _money(row.cost_per_correct)
        lines.append("| " + " | ".join([
            DISPLAY.get(row.pipeline, row.pipeline), _money(api_1k), _money(row.cost_per_1k), correct,
            f"{row.em:.3f}", f"{row.f1:.3f}", _pct(row.faithful),
            f"{row.false_abstention:.1%}", f"{row.true_abstention:.1%}",
            f"{row.decision_share:.1%}", f"{row.context_tokens:.0f}",
        ]) + " |")
    return lines


def _mechanism(summaries: list[PipelineSummary], route_loss: float | None) -> list[str]:
    by_name = {row.pipeline: row for row in summaries}
    baseline = by_name.get("P0")
    lines = ["| pipeline | context token reduction vs P0 | abstained | true abstention | "
             "routed to G-small | quality loss vs large | decision share |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in summaries:
        routed = "—" if row.routed_small_share is None else f"{row.routed_small_share:.1%}"
        loss = route_loss if row.pipeline == "P6" else None
        if baseline is None:
            reduction = "—"
        else:
            reduction = f"{token_reduction(row.context_tokens, baseline.context_tokens):.1%}"
        lines.append(
            f"| {DISPLAY.get(row.pipeline, row.pipeline)} | {reduction} | "
            f"{(row.handoffs / row.queries) if row.queries else 0:.1%} | {row.true_abstention:.1%} | "
            f"{routed} | {_num(loss)} | {row.decision_share:.1%} |"
        )
    return lines + [""]


def _savings_line(summaries: list[PipelineSummary]) -> str:
    name, saving = quality_fixed_savings(summaries)
    reference = next((row for row in summaries if row.pipeline == "P1"), None)
    if reference is None:
        return "P1 is not in this group."
    if name is None:
        return "No pipeline sits within 2 EM points of P1."
    if name == "P1":
        return (
            f"P1 EM is {reference.em:.3f} at {_money(reference.cost_per_1k)} per 1k queries. "
            "No other pipeline is within 2 EM points of it."
        )
    if saving is None:
        return f"The cheapest pipeline within 2 EM points of P1 is {name}."
    return (
        f"P1 EM is {reference.em:.3f} at {_money(reference.cost_per_1k)} per 1k queries. "
        f"The cheapest pipeline within 2 EM points is {name}, "
        f"saving {saving:.1%} against P1."
    )


def _p9_line(summaries: list[PipelineSummary]) -> str:
    by_name = {row.pipeline: row for row in summaries}
    left, right = by_name.get("P5"), by_name.get("P9")
    if left is None or right is None:
        return "P5 or P9 is missing, so the architecture control is incomplete."
    return (
        f"P5 (Jev decisions) EM {left.em:.3f} at {_money(left.cost_per_1k)}/1k; "
        f"P9 (same stages, cheap LLM) EM {right.em:.3f} at {_money(right.cost_per_1k)}/1k. "
        "Both run the same stages, so the gap is the decision model."
    )


def _repriced(row: PipelineSummary, human: float, multiplier: float, cfg: dict, *, list_price: bool) -> float:
    total = pipeline_total(
        row.api_cost, row.queries, float(cfg["cost_model"]["retrieval_per_query_usd"]),
        row.handoffs, human, row.jev_cost, row.jev_input_tokens,
        float(cfg["jev"]["price_in_per_m"]), multiplier, list_price=list_price,
    )
    return (total / row.queries * 1000) if row.queries else 0.0


def _sensitivity(summaries: list[PipelineSummary], cfg: dict) -> list[str]:
    wanted = [name for name in ("P0", "P1", "P3", "P5", "P8", "P9") if any(s.pipeline == name for s in summaries)]
    if not wanted:
        return ["This group has none of P0, P1, P3, P5, P8 or P9.", ""]
    by_name = {row.pipeline: row for row in summaries}
    lines = ["| scenario | " + " | ".join(wanted) + " |", "|---|" + "---|" * len(wanted)]
    for multiplier in cfg["cost_model"]["jev_price_multipliers"]:
        cells = [_money(_repriced(by_name[name], _headline(cfg), float(multiplier), cfg, list_price=True))
                 for name in wanted]
        lines.append(f"| Jev price ×{multiplier:g} | " + " | ".join(cells) + " |")
    for human in cfg["cost_model"]["human_handoff_usd"]:
        cells = [_money(_repriced(by_name[name], float(human), 1.0, cfg, list_price=False)) for name in wanted]
        lines.append(f"| human handoff {_money(float(human))} | " + " | ".join(cells) + " |")
    return lines


def _context_line(summaries: list[PipelineSummary]) -> str:
    by_name = {row.pipeline: row for row in summaries}
    full, pruned = by_name.get("P0"), by_name.get("P3")
    if full is None or pruned is None:
        return "P0 or P3 is missing, so the full versus reranked context size is not available."
    return (
        f"P0 keeps {full.context_tokens:.0f} context tokens, EM {full.em:.3f}, {_money(full.cost_per_1k)}/1k. "
        f"P3 keeps {pruned.context_tokens:.0f} tokens, EM {pruned.em:.3f}, {_money(pruned.cost_per_1k)}/1k."
    )


def _per_1k(total: float, queries: int) -> float:
    return total / queries * 1000 if queries else 0.0


def _cost_breakdown(summaries: list[PipelineSummary], cfg: dict) -> list[str]:
    """API spend, local compute and the hypothetical human handoff, kept apart."""
    compute = cfg["compute_cost"]
    rates = {name: float(rate) for name, rate in compute["usd_per_hour"].items()}
    headline = compute["headline"]
    human = _headline(cfg)
    retrieval = float(cfg["cost_model"]["retrieval_per_query_usd"])
    lines = [
        f"API is logged OpenRouter spend. Compute is the measured wall time of stages that ran on the "
        f"{compute['local_device']} (the bge cross-encoder in P2), priced at the `{headline}` rate "
        f"(${rates[headline]:.3f}/h) as if that hardware were fully used. Retrieval is the assumed flat "
        f"first-stage search cost and counts as compute. Handoff is hypothetical: abstained queries × "
        f"{_money(human)}.",
        "",
        "| pipeline | API $/1k | local ms/query | compute $/1k | retrieval $/1k | API+compute $/1k | "
        "handoff $/1k | total $/1k |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        api = _per_1k(row.api_cost, row.queries)
        local = compute_usd(row.compute_ms, rates[headline])
        compute_1k = _per_1k(local, row.queries)
        retrieval_1k = retrieval * 1000
        handoff = _per_1k(row.handoffs * human, row.queries)
        machine = api + compute_1k + retrieval_1k
        lines.append(
            f"| {DISPLAY.get(row.pipeline, row.pipeline)} | {_money(api)} | "
            f"{row.compute_ms / row.queries if row.queries else 0:.0f} | "
            f"{_money(compute_1k)} | {_money(retrieval_1k)} | {_money(machine)} | {_money(handoff)} | "
            f"{_money(machine + handoff)} |"
        )
    local_rows = [row for row in summaries if row.compute_ms > 0]
    for row in local_rows:
        priced = ", ".join(f"{name} {_money(_per_1k(compute_usd(row.compute_ms, rate), row.queries))}"
                           for name, rate in rates.items())
        lines += ["", f"{row.pipeline} compute $/1k at each rate: {priced}."]
    return lines + [""]


def _em_deltas(traces: list[CallLog], generator: str, reference: str = "P0") -> list[str]:
    """EM minus the reference pipeline on the same answerable questions, with a paired bootstrap CI."""
    per: dict[str, dict[str, float]] = {}
    for row in traces:
        if row.meta.get("generator_size") == generator and row.meta.get("answerable"):
            per.setdefault(row.variant, {})[row.example_id] = float(row.meta.get("em") or 0.0)
    base = per.get(reference)
    if not base:
        return []
    lines = [f"EM minus {reference} on the same answerable questions (paired bootstrap 95% CI).", "",
             "| pipeline | n | ΔEM | 95% CI |", "|---|---:|---:|---|"]
    for name in sorted(per, key=lambda n: (int(n[1:].rstrip("o")), n)):
        if name == reference:
            continue
        shared = sorted(set(per[name]) & set(base))
        interval = paired_difference_ci([per[name][q] for q in shared], [base[q] for q in shared])
        lines.append(
            f"| {DISPLAY.get(name, name)} | {len(shared)} | {interval.mean:+.3f} | "
            f"({interval.low:+.3f}, {interval.high:+.3f}) |"
        )
    return lines + [""]


def _chart(path: Path, summaries: list[PipelineSummary]) -> None:
    figure, axes = plt.subplots(figsize=(8, 5))
    axes.scatter([row.cost_per_1k for row in summaries], [row.em for row in summaries])
    for row in summaries:
        axes.annotate(row.pipeline, (row.cost_per_1k, row.em))
    axes.set_xlabel("$ / 1k queries, with the headline handoff cost")
    axes.set_ylabel("exact match")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


TAG_PARTS = ("a13", "f14")


def tag_parts(tag: str) -> list[str]:
    """Split a run tag into its known parts: `a13` (abstain v2), `f14` (filter v2), or both."""
    parts, rest = [], tag
    while rest:
        part = next((p for p in TAG_PARTS if rest.startswith(p)), None)
        if part is None:
            raise ValueError(f"unknown run tag {tag!r}; known parts: {', '.join(TAG_PARTS)}")
        parts.append(part)
        rest = rest[len(part):]
    return parts


def apply_tag(cfg: dict, tag: str, setting: str, settings: Settings | None = None) -> dict:
    """The config a tagged run used: thresholds replaced by the pre-registered choices."""
    import copy

    cfg = copy.deepcopy(cfg)
    for part in tag_parts(tag):
        if part == "a13":
            from jevbench.roles.blockC.abstain_v2 import chosen_threshold as abstain_choice

            cfg["thresholds"]["abstain"] = abstain_choice(setting, settings)
        elif part == "f14":
            from jevbench.roles.blockC.filter_v2 import chosen_threshold as filter_choice

            cfg["thresholds"]["filter"] = filter_choice(setting, settings)
    return cfg


def _tag_line(settings: Settings, prefix: str, tag: str) -> list[str]:
    if not tag:
        return []
    names = tagged_pipelines(settings, prefix, tag)
    shown = ", ".join(names) if names else "none"
    return [
        f"Tag `{tag}`: pipelines with a `{tag}` rerun ({shown}) are read from it, with the thresholds "
        "in the line above; every other pipeline is its untagged run, at the earlier thresholds.",
        "",
    ]


def write_block_c_report(settings: Settings | None = None, tag: str = "") -> Path:
    """The original 100-question report, plus one report per expansion dataset that has logs.

    With `tag`, tagged reruns replace their untagged pipelines and the files get a `_<tag>` suffix,
    so the earlier reports stay as they were.
    """
    settings = settings or get_settings()
    if tag:
        tag_parts(tag)
    tail = f"_{tag}" if tag else ""
    cfg = block_c_config()
    out = settings.results_dir / "blockC"
    out.mkdir(parents=True, exist_ok=True)
    original = apply_tag(cfg, tag, "original", settings) if tag else cfg
    path = _write_report(
        "# Block C — RAG cost" + (f" (tag {tag})" if tag else ""), SCOPE, original,
        _settings_line(original), load_traces(settings, tag=tag), "c_",
        out, tail, settings, _tag_line(settings, "c_", tag),
    )
    for dataset in DATASETS:
        prefix = f"{cfg['expansion']['budget_prefix']}{dataset}_"
        traces = load_traces(settings, prefix, tag)
        if not traces:
            continue
        suite = suite_config(dataset, settings)
        if tag:
            suite = apply_tag(suite, tag, dataset, settings)
        _write_report(
            f"# Block C — RAG cost, {dataset} expansion" + (f" (tag {tag})" if tag else ""),
            EXPANSION_SCOPE[dataset], suite,
            _settings_line(suite, f"`calibration_{dataset}.md` ({dataset} dev split only)"),
            traces, prefix, out, f"_{dataset}{tail}", settings, _tag_line(settings, prefix, tag),
        )
    return path


def _write_report(title: str, scope: str, cfg: dict, settings_line: str, traces: list[CallLog],
                  prefix: str, out: Path, suffix: str, settings: Settings,
                  tag_line: list[str] | None = None) -> Path:
    human = _headline(cfg)
    lines = [
        title,
        "",
        scope,
        "",
        settings_line,
        "",
        *(tag_line or []),
        f"Headline handoff cost is {_money(human)} per abstained query. "
        f"Retrieval is {_money(float(cfg['cost_model']['retrieval_per_query_usd']))} per query. "
        f"Logged non-cached API spend is {_money(spent_usd(settings, prefix, count_cached=False))}.",
        "",
        "Latency is not reported here: stage results are shared across pipelines and many decision "
        "calls replay from the disk cache, so wall times differ by run order (P4/P5 with G-small were "
        "the visible case). Latency claims rest on Block B's uncached calls and on Block D. P3-open and "
        "P4-open repeat P3 and P4 with Clef-Flash in the Jev slots, same top-k and thresholds.",
        "",
        "Jev price rows replace logged Jev usage with input tokens times the list price "
        "times the multiplier. Human-handoff rows keep the logged usage cost.",
        "",
    ]
    grouped: dict[str, list[PipelineSummary]] = {}
    for row in summarise(
        traces, retrieval_per_query=float(cfg["cost_model"]["retrieval_per_query_usd"]),
        human_usd=human, jev_price_per_m=float(cfg["jev"]["price_in_per_m"]),
    ):
        grouped.setdefault(row.generator, []).append(row)

    if not grouped:
        lines.append("No Block C traces yet.")
    large_p5 = next((row for row in grouped.get("large", []) if row.pipeline == "P5"), None)
    for generator, rows in sorted(grouped.items()):
        routed = next((row for row in rows if row.pipeline == "P6"), None)
        lines += [f"## {generator}", "", *_matrix(rows), "", *_em_deltas(traces, generator),
                  "### Cost breakdown", "",
                  *_cost_breakdown(rows, cfg), "### Where the cost goes", "",
                  *_mechanism(rows, routing_quality_loss(routed, large_p5)),
                  _savings_line(rows), "", _p9_line(rows), "",
                  _context_line(rows), "", "### Sensitivity ($/1k)",
                  "", *_sensitivity(rows, cfg), ""]
        _chart(out / f"cost_vs_em_{generator}{suffix}.png", rows)

    path = out / f"report{suffix}.md"
    path.write_text("\n".join(lines) + "\n")
    return path

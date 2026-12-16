"""Block B report: one table per dimension and the Pareto charts.

Reads every `runs/b_*` log, so it can be regenerated after any partial run. The main
comparison table uses V1; the variant table shows what batching, reasoning and
self-consistency change.
"""

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.analysis.pareto import ParetoPoint, pareto_front
from jevbench.engine.budget import block_b_config
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.metrics.bootstrap import mcnemar
from jevbench.roles.blockB.compare import Comparison, compare_to_jev, holm, penalise_invalid, quality_interval
from jevbench.roles.blockB.metrics import (
    calibration_of,
    consistency,
    correctness,
    cost_of,
    format_reliability,
    latency_of,
    quality_of,
    selective_of,
    wording_sensitivity,
)
from jevbench.roles.blockB.subset import ROLES
from jevbench.settings import Settings, get_settings


def load_rows(settings: Settings | None = None) -> list[CallLog]:
    settings = settings or get_settings()
    rows = []
    for path in sorted(settings.runs_dir.glob("b_*/calls.jsonl")):
        if path.parent.name.startswith("b_t3_"):
            continue  # option-name invariance (checklist T3) has its own report
        rows.extend(JsonlLogger(path.parent.name, settings).read())
    return [row for row in rows if not row.warmup]


def with_retry(rows: list[CallLog]) -> list[CallLog]:
    """V1 rows with every invalid one replaced by its single schema retry (variant V1-retry).

    The retry row is relabelled V1 and marked `retried`, so the headline numbers are the
    post-retry ones; the first-attempt invalid rate stays available from the raw rows.
    """
    retries = {(row.role, row.model_requested, row.example_id): row
               for row in rows if row.variant == "V1-retry"}
    out = []
    for row in rows:
        if row.variant == "V1-retry":
            continue
        retry = retries.get((row.role, row.model_requested, row.example_id))
        if row.variant == "V1" and not row.valid_output and retry is not None:
            row = retry.model_copy(update={"variant": "V1", "meta": {**retry.meta, "retried": True}})
        out.append(row)
    return out


def first_attempt_invalid(rows: list[CallLog], role: str, model: str) -> float | None:
    group = [row for row in _v1(rows) if row.role == role and row.model_requested == model]
    return sum(not row.valid_output for row in group) / len(group) if group else None


def _v1(rows: list[CallLog]) -> list[CallLog]:
    return [row for row in rows if row.variant == "V1" and "repeat" not in row.meta
            and "paraphrase" not in row.meta]


def _cells(role: str, rows: list[CallLog], model: str) -> list[str]:
    group = [row for row in _v1(rows) if row.model_requested == model]
    if not group:
        return []
    quality = quality_interval(role, group, model)
    calibrated = calibration_of(group)
    selective = selective_of(group)
    latency, cost = latency_of(group), cost_of(group)
    reliability = format_reliability(group)
    return [
        model,
        str(quality.units) if quality else "—",
        f"{quality.value:.3f}" if quality else "—",
        f"{quality.low:.3f}–{quality.high:.3f}" if quality else "—",
        f"{calibrated.ece:.3f}" if calibrated else "—",
        f"{calibrated.brier:.3f}" if calibrated else "—",
        f"{selective['aurc']:.3f}" if selective else "—",
        f"{latency['p50']:.0f}/{latency['p95']:.0f}",
        f"{cost['per_1k']:.4f}",
        f"{reliability['invalid_rate']:.1%}",
    ]


def _comparison_table(role: str, rows: list[CallLog], raw: list[CallLog]) -> list[str]:
    role_rows = [row for row in rows if row.role == role]
    models = sorted({row.model_requested for row in role_rows})
    header = ["model", "units", "quality", "95% CI", "ECE", "Brier", "AURC", "p50/p95 ms", "$/1k",
              "invalid", "invalid 1st try"]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for model in models:
        cells = _cells(role, role_rows, model)
        if cells:
            first = first_attempt_invalid(raw, role, model)
            lines.append("| " + " | ".join(cells + ["—" if first is None else f"{first:.1%}"]) + " |")
    return lines


def _variant_table(role: str, rows: list[CallLog]) -> list[str]:
    role_rows = [row for row in rows if row.role == role and "repeat" not in row.meta]
    lines = ["| model | variant | quality | $/1k | p95 ms |", "|---|---|---:|---:|---:|"]
    grouped: dict[tuple[str, str], list[CallLog]] = defaultdict(list)
    for row in role_rows:
        if "paraphrase" not in row.meta:
            grouped[(row.model_requested, row.variant)].append(row)
    for (model, variant), group in sorted(grouped.items()):
        quality = quality_of(role, penalise_invalid(role, group)).get(model)
        cost, latency = cost_of(group), latency_of(group)
        lines.append(
            f"| {model} | {variant} | {quality.value:.3f} | {cost['per_1k']:.4f} | {latency['p95']:.0f} |"
            if quality else f"| {model} | {variant} | — | — | — |"
        )
    return lines


def _robustness_table(role: str, rows: list[CallLog]) -> list[str]:
    role_rows = [row for row in rows if row.role == role]
    lines = ["| model | repeat flip | prob std | paraphrase flip | permutation flip |",
             "|---|---:|---:|---:|---:|"]
    models = sorted({row.model_requested for row in role_rows})
    for model in models:
        group = [row for row in role_rows if row.model_requested == model]
        stable = consistency(group)
        wording = wording_sensitivity(group)
        if not stable["items"] and wording["paraphrase_flip_rate"] == 0.0:
            continue
        lines.append(
            f"| {model} | {stable['flip_rate']:.1%} | {stable['prob_std']:.3f} | "
            f"{wording['paraphrase_flip_rate']:.1%} | {wording['permutation_flip_rate']:.1%} |"
        )
    return lines


def comparisons(role: str, rows: list[CallLog], jev_model: str, margin: float) -> list[Comparison]:
    role_rows = _v1([row for row in rows if row.role == role])
    results = []
    for model in sorted({row.model_requested for row in role_rows} - {jev_model}):
        result = compare_to_jev(role, role_rows, jev_model, model, margin)
        if result is not None:
            results.append(result)
    return results


def _mcnemar_cell(role: str, rows: list[CallLog], jev_model: str, model: str) -> str:
    """Decision-level McNemar with invalid outputs as wrong. Ranking has no decision to match."""
    if role == "a1_rerank":
        return "—"
    role_rows = penalise_invalid(role, _v1([row for row in rows if row.role == role]))

    def flags(name: str) -> dict[str, bool]:
        return {row.example_id: bool(correctness(row)) for row in role_rows
                if row.model_requested == name and correctness(row) is not None}

    jev, other = flags(jev_model), flags(model)
    shared = sorted(set(jev) & set(other))
    if not shared:
        return "—"
    result = mcnemar([jev[i] for i in shared], [other[i] for i in shared])
    return f"{result['only_a']:.0f}/{result['only_b']:.0f} (χ² {result['statistic']:.2f})"


def _paired_tests(role: str, rows: list[CallLog], jev_model: str, results: list[Comparison],
                  margin: float, adjusted: dict[tuple[str, str], float]) -> list[str]:
    lines = [
        f"Model minus Jev on shared units; invalid outputs count as wrong. Equivalence needs the 90% "
        f"interval inside ±{margin:g}. MDD is the smallest difference this sample detects with 80% power. "
        f"p is two-sided, from the bootstrap standard error (normal approximation); "
        f"Holm adjusts it over all {len(adjusted)} comparisons of the "
        "report. The verdict column is unadjusted; `Holm` says whether the difference survives.",
        "",
        "| model | units | model / Jev | Δ (95% CI) | 90% CI | MDD | verdict | p | Holm p | Holm | "
        "McNemar only Jev/only model |",
        "|---|---:|---|---|---|---:|---|---:|---:|---|---|",
    ]
    for c in results:
        p_holm = adjusted[(role, c.model)]
        lines.append(
            f"| {c.model} | {c.units} | {c.model_quality:.3f} / {c.jev_quality:.3f} | {c.diff:+.3f} "
            f"({c.low95:+.3f}, {c.high95:+.3f}) | ({c.low90:+.3f}, {c.high90:+.3f}) | {c.mdd:.3f} | "
            f"{c.verdict} | {c.p_value:.3f} | {p_holm:.3f} | {'significant' if p_holm < 0.05 else 'n.s.'} | "
            f"{_mcnemar_cell(role, rows, jev_model, c.model)} |"
        )
    return lines


def pareto_points(role: str, rows: list[CallLog]) -> list[ParetoPoint]:
    role_rows = [row for row in rows if row.role == role and row.variant == "V1"
                 and "repeat" not in row.meta and "paraphrase" not in row.meta]
    points = []
    for model in sorted({row.model_requested for row in role_rows}):
        group = [row for row in role_rows if row.model_requested == model]
        quality = quality_of(role, group).get(model)
        if quality is None:
            continue
        points.append(ParetoPoint(
            role, model, quality.value, cost_of(group)["per_1k"], latency_of(group)["p95"],
        ))
    return points


def _chart(points: list[ParetoPoint], x_of, xlabel: str, path: Path, log_x: bool) -> None:
    if not points:
        return
    front = {id(point) for point in pareto_front(points)}
    fig, ax = plt.subplots(figsize=(8, 5))
    xs = [x_of(point) for point in points]
    ys = [point.quality for point in points]
    ax.scatter(xs, ys, c=["#1f77b4" if id(point) in front else "#bbbbbb" for point in points])
    for point, x in zip(points, xs):
        ax.annotate(point.model.split("/")[-1], (x, point.quality), fontsize=7, xytext=(4, 4),
                    textcoords="offset points")
    ordered = sorted((point for point in points if id(point) in front), key=x_of)
    ax.plot([x_of(point) for point in ordered], [point.quality for point in ordered], color="#1f77b4")
    if log_x:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(points[0].role + " quality")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def savings_line(points: list[ParetoPoint], results: list[Comparison], jev_model: str) -> str:
    """Cost of Jev against the cheapest LLM that is not significantly worse, with the verdict."""
    jev = next((point for point in points if point.model == jev_model), None)
    if jev is None:
        return ""
    cost = {point.model: point.cost_usd_per_1k for point in points}
    peers = [c for c in results if c.verdict != "Jev better" and c.model in cost]
    if not peers:
        return f"Every LLM is significantly below Jev ({jev.quality:.3f}) on this role."
    best = min(peers, key=lambda c: cost[c.model])
    ratio = f"{cost[best.model] / jev.cost_usd_per_1k:.0f}x" if jev.cost_usd_per_1k else "n/a"
    return (f"Jev costs ${jev.cost_usd_per_1k:.4f}/1k. The cheapest LLM not significantly worse is "
            f"{best.model} at ${cost[best.model]:.4f}/1k ({ratio}); its verdict is **{best.verdict}**, "
            f"Δ {best.diff:+.3f}, MDD {best.mdd:.3f}.")


def write_block_b_report(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    cfg = block_b_config()
    raw = load_rows(settings)
    rows = with_retry(raw)
    out_dir = settings.results_dir / "blockB"
    out_dir.mkdir(parents=True, exist_ok=True)

    margin = float(cfg.get("equivalence_margin", 0.05))
    jev_model = cfg["jev"]["id"]
    lines = ["# Block B — Jev vs LLM", "",
             "V1 is the head-to-head comparison. Every model, Jev included, runs live on the same items. "
             "Quality counts invalid or failed outputs as wrong; the 95% CI resamples whole units "
             "(queries for a1/a2, answers for a5, examples otherwise) and recomputes the same metric. "
             "ECE and Brier are blank where the model returned no probabilities. An invalid first "
             "answer from an LLM was asked once more (variant V1-retry); `invalid` is after that retry, "
             "`invalid 1st try` before it.", ""]
    by_role = {role: comparisons(role, rows, jev_model, margin) for role in ROLES}
    keys = [(role, c.model) for role, results in by_role.items() for c in results]
    adjusted = dict(zip(keys, holm([c.p_value for results in by_role.values() for c in results]), strict=True))
    for role in ROLES:
        results = by_role[role]
        lines += [f"## {role}", "", "### V1 comparison", ""]
        lines += _comparison_table(role, rows, raw)
        lines += ["", "### Paired against Jev", ""]
        lines += _paired_tests(role, rows, jev_model, results, margin, adjusted)
        lines += ["", "### Variants", ""]
        lines += _variant_table(role, rows)
        lines += ["", "### Consistency and wording", ""]
        lines += _robustness_table(role, rows)

        points = pareto_points(role, rows)
        _chart(points, lambda p: p.cost_usd_per_1k, "$ / 1k decisions",
               out_dir / f"pareto_{role}_cost.png", True)
        _chart(points, lambda p: p.latency_p95_ms, "p95 latency (ms)",
               out_dir / f"pareto_{role}_latency.png", False)
        lines += ["", savings_line(points, results, jev_model), ""]

    report = out_dir / "report.md"
    report.write_text("\n".join(lines) + "\n")
    _write_json(out_dir / "comparisons.json", by_role, adjusted, rows, raw)
    return report


def _write_json(path: Path, by_role: dict[str, list[Comparison]], adjusted: dict[tuple[str, str], float],
                rows: list[CallLog], raw: list[CallLog]) -> None:
    """Every paired comparison and per-model quality, so paper numbers can cite a JSON field."""
    import json
    from dataclasses import asdict

    payload: dict = {}
    for role, results in by_role.items():
        models = sorted({row.model_requested for row in _v1(rows) if row.role == role})
        quality = {}
        for model in models:
            group = [row for row in _v1(rows) if row.role == role and row.model_requested == model]
            interval = quality_interval(role, group, model)
            quality[model] = {
                "quality": interval.value if interval else None,
                "ci95": [interval.low, interval.high] if interval else None,
                "units": interval.units if interval else None,
                "invalid_after_retry": format_reliability(group)["invalid_rate"],
                "invalid_first_try": first_attempt_invalid(raw, role, model),
                "cost_per_1k": cost_of(group)["per_1k"],
            }
        payload[role] = {
            "quality": quality,
            "vs_jev": [{**asdict(c), "p_holm": adjusted[(role, c.model)]} for c in results],
        }
    path.write_text(json.dumps(payload, indent=2) + "\n")

"""Render a Block A run log into a Markdown summary.

The report reads only the JSONL log, so it can be regenerated for any past run.
"""

from collections import defaultdict
from pathlib import Path

from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.metrics.bootstrap import bootstrap_ci
from jevbench.settings import Settings, get_settings


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(pct / 100 * (len(ordered) - 1))))]


def overview(rows: list[CallLog]) -> str:
    usable = [row for row in rows if not row.warmup]
    lines = ["# Run overview", ""]
    lines.append(f"- decisions: {len(usable)}")
    lines.append(f"- valid outputs: {sum(r.valid_output for r in usable)} "
                 f"({sum(r.valid_output for r in usable) / len(usable):.1%})" if usable else "- no rows")
    lines.append(f"- total cost: ${sum(r.cost_usd for r in usable):.4f}")
    lines.append(f"- cached responses: {sum(r.cached for r in usable)}")
    lines.append(f"- errors: {sum(bool(r.error_type) for r in usable)}")

    by_model: dict[str, list[CallLog]] = defaultdict(list)
    for row in usable:
        by_model[row.model_requested].append(row)

    lines += ["", "## Per model", "",
              "| model | calls | valid | p50 ms | p95 ms | cost $ | returned |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for model, group in sorted(by_model.items()):
        latency = [row.latency_ms for row in group if not row.cached]
        returned = sorted({row.model_returned for row in group if row.model_returned})
        lines.append(
            f"| {model} | {len(group)} | {sum(r.valid_output for r in group)} | "
            f"{_percentile(latency, 50):.0f} | {_percentile(latency, 95):.0f} | "
            f"{sum(r.cost_usd for r in group):.4f} | {', '.join(returned) or '—'} |"
        )
    return "\n".join(lines)


def latency_ci(rows: list[CallLog], model: str) -> str:
    values = [row.latency_ms for row in rows if row.model_requested == model and not row.cached and not row.warmup]
    interval = bootstrap_ci(values)
    return f"{model}: mean {interval.mean:.0f} ms (95% CI {interval.low:.0f}-{interval.high:.0f}, n={len(values)})"


def write_report(run_id: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    logger = JsonlLogger(run_id, settings)
    rows = logger.read()
    out_dir = settings.results_dir / "blockA" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = out_dir / "summary.md"
    summary.write_text(overview(rows) + "\n")
    return summary

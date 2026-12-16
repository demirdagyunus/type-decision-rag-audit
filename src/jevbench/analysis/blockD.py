"""Block D report: latency, load, batching and whether the service stayed up.

The soak here is the configured window, shorter than the plan's 30–60 minutes.
Chunk counts above the synthetic payloads, and a GPU-level breakdown, are out of
scope: this block measures the hosted service, not a device.
"""

import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.engine.budget import block_d_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockD.metrics import (
    classify_error,
    decision_change_rate,
    gold_rank,
    latency_knee,
    mean,
    message_parseable,
    network_share,
    percentile,
    spearman,
)
from jevbench.settings import Settings, get_settings


def load_rows(settings: Settings | None = None) -> list[CallLog]:
    settings = settings or get_settings()
    paths = sorted(path for path in settings.runs_dir.glob("d_serving-*/calls.jsonl"))
    if not paths:
        return []
    return JsonlLogger(paths[-1].parent.name, settings).read()


def _ms(value: float) -> str:
    return f"{value:.0f}"


def _latency_table(rows: list[CallLog]) -> list[str]:
    groups: dict[tuple[str, str], list[CallLog]] = defaultdict(list)
    for row in rows:
        if row.role != "d1":
            continue
        groups[(str(row.meta.get("factor")), str(row.meta.get("level")))].append(row)
    lines = ["| factor | level | n | p50 | p95 | p99 | mean | server p50 | network share | errors |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key in sorted(groups):
        sample = groups[key]
        latencies = [row.latency_ms for row in sample if row.http_status == 200]
        servers = [row.server_latency_ms for row in sample if row.server_latency_ms is not None]
        share = network_share(percentile(latencies, 50), percentile(servers, 50) if servers else None)
        errors = sum(row.http_status != 200 for row in sample)
        lines.append(
            f"| {key[0]} | {key[1]} | {len(sample)} | {_ms(percentile(latencies, 50))} | "
            f"{_ms(percentile(latencies, 95))} | {_ms(percentile(latencies, 99))} | "
            f"{_ms(mean(latencies))} | {_ms(percentile(servers, 50)) if servers else '—'} | "
            f"{'—' if share is None else f'{share:.0%}'} | {errors} |"
        )
    return lines


def _load_levels(rows: list[CallLog]) -> list[tuple[int, float, float, float]]:
    grouped: dict[int, list[CallLog]] = defaultdict(list)
    for row in rows:
        if row.role == "d2" and row.meta.get("phase") == "load":
            grouped[int(row.meta.get("concurrency") or 0)].append(row)
    levels = []
    for concurrency in sorted(grouped):
        sample = grouped[concurrency]
        ok = [row for row in sample if row.http_status == 200]
        span = (max(row.t_end for row in sample) - min(row.t_start for row in sample)) if sample else 0
        qps = len(sample) / span if span > 0 else 0.0
        error_rate = 1 - (len(ok) / len(sample) if sample else 0)
        levels.append((concurrency, percentile([row.latency_ms for row in ok], 95), error_rate, qps))
    return levels


def _load_table(levels: list[tuple[int, float, float, float]], knee: int | None) -> list[str]:
    lines = ["| concurrency | QPS | p95 ms | error rate | |", "|---:|---:|---:|---:|---|"]
    for concurrency, p95, error_rate, qps in levels:
        mark = "knee" if concurrency == knee else ""
        lines.append(f"| {concurrency} | {qps:.2f} | {_ms(p95)} | {error_rate:.1%} | {mark} |")
    return lines


def _half(rows: list[CallLog]) -> tuple[list[CallLog], list[CallLog]]:
    ordered = sorted(rows, key=lambda row: row.t_start)
    mid = len(ordered) // 2
    return ordered[:mid], ordered[mid:]


def _batch_section(rows: list[CallLog], window: int) -> list[str]:
    calls = [row for row in rows if row.role == "d3" and row.variant in {"S1", "S2", "S3"}]
    by_strategy: dict[str, list[CallLog]] = defaultdict(list)
    for row in calls:
        by_strategy[str(row.meta.get("strategy"))].append(row)
    score_rows = {row.variant: row for row in rows if row.variant in {"S1-scores", "S2-scores", "S3-scores"}}
    lines = ["| strategy | calls | p50 ms | cost | gold rank | fits 32k |",
             "|---|---:|---:|---:|---:|---|"]
    parsed: dict[str, list[float]] = {}
    for name in ("S1", "S2", "S3"):
        sample = by_strategy.get(name, [])
        ok = [row for row in sample if row.http_status == 200]
        cost = sum(row.cost_usd for row in sample)
        largest = max((row.input_tokens for row in sample), default=0)
        fits = "yes" if sample and largest <= window and all(row.http_status == 200 for row in sample) else "no"
        stored = score_rows.get(f"{name}-scores")
        scores = list(stored.meta.get("scores") or []) if stored else []
        gold = int(stored.meta["gold_index"]) if stored and "gold_index" in stored.meta else 0
        rank = gold_rank(scores, gold)
        numbers = [float(score) for score in scores if isinstance(score, (int, float))]
        if len(numbers) == len(scores) and numbers:
            parsed[name] = numbers
        lines.append(
            f"| {name} | {len(sample)} | {_ms(percentile([row.latency_ms for row in ok], 50))} | "
            f"${cost:.4f} | {rank if rank is not None else '—'} | {fits} |"
        )
    correlation = spearman(parsed["S1"], parsed["S2"]) if "S1" in parsed and "S2" in parsed else None
    lines.append("")
    if correlation is None:
        lines.append("S1 and S2 scores could not be correlated.")
    else:
        lines.append(
            f"Spearman correlation of S1 and S2 scores is {correlation:.2f}. "
            "A value near 1 means packing the chunks into one payload did not reshuffle them."
        )
    return lines


def _consistency(rows: list[CallLog]) -> str:
    sample = [row for row in rows if row.variant == "repeat" and row.http_status == 200]
    labels = []
    probs = []
    for row in sample:
        answers = row.decision if isinstance(row.decision, dict) else {}
        answer = next(iter(answers.values()), {}) if answers else {}
        if not isinstance(answer, dict):
            continue
        noul = answer.get("noul")
        if answer.get("choice"):
            label = str(answer["choice"])
        elif isinstance(noul, (int, float)):
            label = "true" if noul >= 0.5 else "false"
        else:
            label = "missing"
        labels.append(label)
        if isinstance(answer.get("noul"), (int, float)):
            probs.append(float(answer["noul"]))
    if len(probs) < 2:
        spread = "—"
    else:
        centre = mean(probs)
        spread = f"{math.sqrt(sum((p - centre) ** 2 for p in probs) / len(probs)):.4f}"
    return (
        f"{len(sample)} repeats. Decision change rate {decision_change_rate(labels):.1%}. "
        f"Probability standard deviation {spread}."
    )


def _errors(rows: list[CallLog]) -> list[str]:
    wanted = [row for row in rows if row.role == "d4" and row.variant in {"malformed", "overflow", "timeout"}]
    lines = ["| mode | status | class | parseable | message |", "|---|---:|---|---|---|"]
    for row in wanted:
        kind = classify_error(row.http_status, row.error_type, row.error_message)
        parseable = message_parseable(row.http_status, row.error_type, row.error_message)
        snippet = row.error_message.replace("\n", " ")[:120]
        lines.append(f"| {row.variant} | {row.http_status} | {kind} | {parseable} | {snippet} |")
    servers = sum(1 for row in rows if 500 <= row.http_status <= 599)
    lines.append("")
    lines.append(f"5xx responses observed across the block: {servers}.")
    overflow = next((row for row in rows if row.variant == "overflow"), None)
    if overflow is not None and overflow.http_status == 200:
        lines.append(
            f"The oversized payload was accepted ({overflow.input_tokens} input tokens billed), "
            "so the context ceiling sits above that request."
        )
    return lines


def _chart(path: Path, levels: list[tuple[int, float, float, float]]) -> None:
    if not levels:
        return
    figure, axes = plt.subplots(figsize=(7, 4))
    axes.plot([level[0] for level in levels], [level[1] for level in levels], marker="o")
    axes.set_xlabel("concurrent requests")
    axes.set_ylabel("p95 latency (ms)")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def write_block_d_report(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    cfg = block_d_config()
    rows = load_rows(settings)
    out = settings.results_dir / "blockD"
    out.mkdir(parents=True, exist_ok=True)
    levels = _load_levels(rows)
    knee = latency_knee([(level[0], level[1], level[2]) for level in levels])
    soak = [row for row in rows if row.variant == "soak"]
    first, second = _half(soak)
    burst = [row for row in rows if row.variant == "burst" and row.http_status == 200]
    steady = [
        row for row in rows
        if row.role == "d2" and row.meta.get("phase") == "load" and row.http_status == 200
        and int(row.meta.get("concurrency") or 0) == int(cfg["burst_concurrency"])
    ]
    limited = [row for row in rows if row.http_status == 429]
    recovery = next((row for row in rows if row.variant == "recovery"), None)
    fallback = next((row for row in rows if row.variant == "fallback"), None)
    baseline = [row for row in rows if row.role == "d1" and row.variant == "baseline" and row.http_status == 200]
    p95 = percentile([row.latency_ms for row in baseline], 95)
    soak_errors = 1 - (sum(row.http_status == 200 for row in soak) / len(soak) if soak else 1)
    providers = sorted({row.provider_served for row in rows if row.provider_served})
    fell_back = bool(fallback and fallback.meta.get("fell_back") and fallback.meta.get("order_kept"))

    lines = [
        "# Block D — serving",
        "",
        "Jev is measured as a hosted service through OpenRouter. Figures are the pinned route's "
        "latency, not a GPU profile. The plan's soak is 30–60 minutes; "
        f"this run held {int(cfg['soak_concurrency'])} concurrent calls for {int(cfg['soak_seconds'])} seconds "
        "and compares the first half of that window with the second.",
        "",
        f"Logged spend ${spent_usd(settings, 'd_', count_cached=False):.3f}. "
        "Mean latency is listed beside the percentiles and is not the headline number.",
        "",
        "## D1 Latency",
        "",
        *_latency_table(rows),
        "",
        "Server time is taken from the response body or a Server-Timing header. "
        "A dash means the response did not carry one, so the network share cannot be split off.",
        "",
        "## D2 Load",
        "",
        *_load_table(levels, knee),
        "",
        f"Latency knee: {knee if knee is not None else 'none within the sweep'}.",
        "",
        f"Soak calls: {len(soak)}. Error rate {soak_errors:.2%}. "
        f"p50 first half {_ms(percentile([row.latency_ms for row in first if row.http_status == 200], 50))} ms, "
        f"second half {_ms(percentile([row.latency_ms for row in second if row.http_status == 200], 50))} ms.",
        "",
        f"Burst p95 {_ms(percentile([row.latency_ms for row in burst], 95))} ms against "
        f"steady concurrency-{int(cfg['burst_concurrency'])} p95 "
        f"{_ms(percentile([row.latency_ms for row in steady], 95))} ms.",
        "",
        f"429 responses: {len(limited)}. "
        + (
            f"Recovery call status {recovery.http_status} in {recovery.latency_ms:.0f} ms."
            if recovery else "No recovery call."
        ),
        "",
        "## D3 Batching",
        "",
        *_batch_section(rows, int(cfg["context_window_tokens"])),
        "",
        "## D4 Reliability",
        "",
        _consistency(rows),
        "",
        *_errors(rows),
        "",
        "Fallback when the host is down: "
        + ("kept retrieval order." if fell_back else "did not keep retrieval order."),
        "",
        f"Providers observed on successful metadata: {', '.join(providers) if providers else 'none'}.",
        "One provider served the run." if len(providers) == 1 else "Provider was missing or changed across calls.",
        "",
        "## Go / no-go template",
        "",
        f"K6 decision-step p95 is {p95:.0f} ms against {int(cfg['p95_limit_ms'])} ms: "
        f"{'inside' if p95 <= float(cfg['p95_limit_ms']) else 'outside'} the template. "
        "The end-to-end +15% clause needs a pipeline latency this block does not collect.",
        "",
        f"K7 soak error rate {soak_errors:.2%} against {float(cfg['soak_error_limit']):.1%}: "
        f"{'inside' if soak_errors <= float(cfg['soak_error_limit']) else 'outside'} the template. "
        f"Fallback {'works' if fell_back else 'did not fire'}.",
        "",
    ]
    path = out / "report.md"
    path.write_text("\n".join(lines) + "\n")
    _chart(out / "latency_vs_concurrency.png", levels)
    return path

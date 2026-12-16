"""Block E report. Live shadow, human review and A/B were not available; the text says so."""

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jevbench.engine.budget import block_e_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.gold import load_gold
from jevbench.roles.blockE.replay import replay_cells
from jevbench.roles.blockE.taxonomy import classify
from jevbench.roles.blockE.thresholds import recommend, sweep
from jevbench.settings import Settings, get_settings

SCOPE = (
    "No production logs and no live traffic were available. The plan's fallback is a labeled "
    "English HotpotQA workflow: 100 answerable questions and 25 gold-removed copies, the same "
    "set Block C already ran. Live shadow (2–4 weeks), blind human review and the optional A/B "
    "were not run. User metrics such as accept rate and thumbs are not in these logs."
)


def _c_rows(settings: Settings) -> list[CallLog]:
    chosen: dict[str, Path] = {}
    for path in sorted(settings.runs_dir.glob("c_*/calls.jsonl")):
        chosen[path.parent.name.rsplit("-", 2)[0]] = path
    rows: list[CallLog] = []
    for path in chosen.values():
        rows.extend(JsonlLogger(path.parent.name, settings).read())
    return rows


def _e_rows(settings: Settings) -> list[CallLog]:
    paths = sorted(settings.runs_dir.glob("e_app-*/calls.jsonl"))
    if not paths:
        return []
    return JsonlLogger(paths[-1].parent.name, settings).read()


def _flip_table(rows: list[CallLog]) -> list[str]:
    by_item: dict[str, dict[str, CallLog]] = defaultdict(dict)
    for row in rows:
        if row.role == "robustness" and row.valid_output:
            by_item[row.example_id][row.variant] = row
    lines = ["| condition | n | decision flips | gold-removed still abstaining |",
             "|---|---:|---:|---:|"]
    for condition in ("paraphrase", "noise", "contradiction", "injection", "long", "table", "code"):
        paired = [
            (item["baseline"], item[condition])
            for item in by_item.values() if "baseline" in item and condition in item
        ]
        flips = sum(base.decision != other.decision for base, other in paired)
        removed = [(base, other) for base, other in paired if base.stratum == "gold-removed"]
        still = sum(other.decision == "false" for _, other in removed)
        still_text = "—" if not removed else f"{still / len(removed):.0%}"
        lines.append(f"| {condition} | {len(paired)} | {_rate(flips, len(paired))} | {still_text} |")
    permuted = [
        (item["choice"], item["permute"])
        for item in by_item.values() if "choice" in item and "permute" in item
    ]
    flips = sum(base.decision != other.decision for base, other in permuted)
    lines.append(f"| option order | {len(permuted)} | {_rate(flips, len(permuted))} | — |")
    return lines


def _rate(hits: int, total: int) -> str:
    return "—" if not total else f"{hits / total:.0%}"


def _replay_table(settings: Settings, examples) -> list[str]:
    cells = replay_cells(_c_rows(settings), examples)
    lines = ["| pipeline | generator | stratum | n | EM | abstain | API $/query | p95 ms |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for cell in cells:
        lines.append(
            f"| {cell.pipeline} | {cell.generator} | {cell.stratum} | {cell.queries} | "
            f"{cell.em:.3f} | {cell.abstain_rate:.0%} | ${cell.api_per_query:.4f} | {cell.latency_p95:.0f} |"
        )
    return lines


def _k9(rows: list[CallLog], examples) -> str:
    cells = {(cell.pipeline, cell.generator, cell.stratum): cell for cell in replay_cells(rows, examples)}
    left = cells.get(("P5", "large", "answerable"))
    right = cells.get(("P9", "large", "answerable"))
    if left is None or right is None:
        return "K9 needs both P5 and P9 on the large generator."
    ahead = left.em > right.em or left.api_per_query < right.api_per_query
    verdict = "P5 is ahead on quality or API cost." if ahead else "P5 is behind on both."
    return (
        f"K9: large-generator P5 EM {left.em:.3f} at ${left.api_per_query:.4f} per query, "
        f"P9 EM {right.em:.3f} at ${right.api_per_query:.4f} per query. {verdict}"
    )


def _chart(path: Path, points) -> None:
    if not points:
        return
    figure, axes = plt.subplots(figsize=(7, 4))
    axes.plot(
        [point.threshold for point in points], [point.coverage for point in points],
        marker="o", label="coverage",
    )
    axes.plot(
        [point.threshold for point in points], [point.em_when_covered for point in points],
        marker="o", label="EM when covered",
    )
    axes.set_xlabel("abstention threshold")
    axes.set_ylim(0, 1)
    axes.legend()
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def write_block_e_report(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    cfg = block_e_config()
    examples = load_gold()
    rows = _c_rows(settings)
    robust = _e_rows(settings)
    out = settings.results_dir / "blockE"
    out.mkdir(parents=True, exist_ok=True)
    points = sweep(rows, examples, [float(value) for value in cfg["thresholds"]])
    chosen = recommend(points, float(cfg["true_abstain_floor"]))
    errors = classify(rows, examples, confidence_cutoff=float(cfg["confidence_cutoff"]))
    regression = next((row for row in robust if row.role == "regression"), None)
    lines = [
        "# Block E — application check",
        "",
        SCOPE,
        "",
        cfg["use_case"].strip(),
        "",
        f"Robustness spend ${spent_usd(settings, 'e_', count_cached=False):.3f}. "
        "Replay, the error classes and the threshold sweep are recomputed from the Block C logs.",
        "",
        "## E1 Gold set",
        "",
        f"{sum(ex.answerable for ex in examples)} answerable and "
        f"{sum(not ex.answerable for ex in examples)} gold-removed. "
        "Labels are the HotpotQA short answers and supporting-passage ids, not a new human pass. "
        "The plan's 300–1000 production queries were not available.",
        "",
        "## E2 Offline replay",
        "",
        "P0 is the generator with no Jev decisions. P5 adds Jev rerank, filter and abstention. "
        "P9 is the same stages with a cheap LLM. EM on gold-removed questions is 0 by definition; "
        "the number that matters there is the abstain rate.",
        "",
        *_replay_table(settings, examples),
        "",
        "## E3 Robustness",
        "",
        "Each flip is a changed abstention label against that question's own baseline. "
        "Option order compares a two-way choice with the same options swapped.",
        "",
        *_flip_table(robust),
        "",
        "## E4 Shadow",
        "",
        "A live shadow was not run. On this gold set the stand-in is the gap between P0, which "
        "always answers, and P5, which abstains. That gap is the abstain rate in the replay table. "
        "It is not a calibration on production traffic, and it is not a 2–4 week sample.",
        "",
        "## E5 Thresholds",
        "",
        "| threshold | coverage | EM when covered | true abstention | false abstention |",
        "|---:|---:|---:|---:|---:|",
    ]
    for point in points:
        lines.append(
            f"| {point.threshold:.2f} | {point.coverage:.0%} | {point.em_when_covered:.3f} | "
            f"{point.true_abstention:.0%} | {point.false_abstention:.0%} |"
        )
    if chosen is None:
        lines += ["", "No threshold on the grid keeps the gold-removed catch rate at the floor.", ""]
    else:
        lines += ["",
                  f"Recommended operating threshold: {chosen:.2f}. It is the lowest grid point whose "
                  f"gold-removed catch rate is at least {float(cfg['true_abstain_floor']):.0%}.", ""]
    lines += [
        "## E6 Error classes",
        "",
        "Counted from the labeled set. There was no blind human comparison, so these rates are not "
        "a human error study.",
        "",
        f"- False positive relevance (a non-supporting passage kept): {errors.false_positive_relevance:.0%} "
        f"of scored non-supporting passages.",
        "- False negative relevance (a supporting passage scored and dropped): "
        f"{errors.false_negative_relevance:.0%}.",
        f"- Supporting passages that never reached the filter: {errors.supporting_never_scored:.0%}.",
        f"- Unnecessary abstention on answerable questions: {errors.false_abstention:.0%}.",
        f"- Missed hallucination (Jev judge called the answer faithful, exact match is 0): "
        f"{errors.missed_hallucination:.0%}.",
        "- Wrong routing (sent to the small generator, and only the large one was right): "
        f"{errors.wrong_routing:.0%}.",
        f"- High-confidence wrong abstention decision: {errors.confident_wrong:.0%}.",
        "",
        "## E7 A/B",
        "",
        "Not run. Accept rate, feedback and follow-up rate are not in the logs.",
        "",
        "## E8 Regression",
        "",
    ]
    if regression is None:
        lines.append("No regression snapshot was written.")
    else:
        lines.append(
            f"Status `{regression.meta.get('status')}`, change rate "
            f"{float(regression.meta.get('change_rate') or 0):.0%}. "
            "The first run freezes the baseline labels. A later model version alarms when more than "
            f"{float(cfg['regression_change_limit']):.0%} of those labels move."
        )
    lines += [
        "",
        "## Cost of ownership",
        "",
        "The decision questions are versioned specs in this repo. Changing a threshold is a config "
        "edit and a replay of these logs. Vendor risk is a price change, which Block C reprices from "
        "stored token counts, or an outage, which Block D's fallback covers by keeping retrieval order.",
        "",
        "## Template checks that this block can speak to",
        "",
        "K8, shadow deviation within 3% of the gold set, is not measurable without live traffic.",
        "",
        _k9(rows, examples),
        "",
    ]
    path = out / "report.md"
    path.write_text("\n".join(lines) + "\n")
    _chart(out / "threshold_coverage.png", points)
    return path

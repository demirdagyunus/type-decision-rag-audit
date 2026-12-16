"""Offline replay of the Block C logs: the same questions with and without Jev."""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.data.types import QAExample
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.gold import stratum_of


@dataclass
class ReplayCell:
    pipeline: str
    generator: str
    stratum: str
    queries: int
    em: float
    abstain_rate: float
    api_per_query: float
    latency_p95: float


def _size(run_id: str) -> str:
    parts = run_id.split("-")
    return parts[1] if len(parts) > 1 else ""


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(0, round(0.95 * (len(ordered) - 1)))
    return ordered[rank]


def replay_cells(traces: list[CallLog], examples: list[QAExample], pipelines: tuple[str, ...] = ("P0", "P5", "P9"),
                 ) -> list[ReplayCell]:
    strata = {ex.example_id: stratum_of(ex) for ex in examples}
    grouped: dict[tuple[str, str, str], list[CallLog]] = defaultdict(list)
    for row in traces:
        if row.role != "trace" or row.variant not in pipelines:
            continue
        question = str(row.meta.get("question_id") or row.example_id)
        stratum = strata.get(question)
        if stratum is None:
            continue
        grouped[(row.variant, _size(row.run_id), stratum)].append(row)
    cells = []
    for key in sorted(grouped):
        rows = grouped[key]
        cells.append(ReplayCell(
            pipeline=key[0], generator=key[1], stratum=key[2], queries=len(rows),
            em=sum(float(row.meta.get("em") or 0.0) for row in rows) / len(rows),
            abstain_rate=sum(bool(row.meta.get("abstained")) for row in rows) / len(rows),
            api_per_query=sum(float(row.meta.get("api_cost_usd") or 0.0) for row in rows) / len(rows),
            latency_p95=_p95([row.latency_ms for row in rows]),
        ))
    return cells

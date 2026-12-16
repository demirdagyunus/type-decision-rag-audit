"""Copy Jev's Block A decisions into a Block B run.

Jev already answered every Block A test item, so its V1 numbers cost nothing the second
time. Rows are re-tagged and restricted to the Block B subset; everything else in the
row (probabilities, cost, latency, gold) stays as measured.
"""

from jevbench.engine.types import DecisionItem
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.settings import Settings, get_settings

ROLE_PREFIX = {
    "a1_rerank": "a1_rerank-",
    "a2_filter": "a2_filter-",
    "a3a": "a3_routing-a3a-",
    "a3b": "a3_routing-a3b-",
    "a4_abstention": "a4_abstention-",
    "a5_groundedness": "a5_groundedness-",
}


def source_logs(role: str, split: str, settings: Settings | None = None,
                dataset: str | None = None, retriever: str | None = None) -> list[CallLog]:
    """Rows from the Block A run of this role and split.

    A1 keeps one log per dataset and retriever. Taking the lexicographically last
    file picked TREC-COVID for a SciFact subset and copied nothing, so the dataset
    and retriever are matched against the run name when the caller knows them.
    """
    settings = settings or get_settings()
    prefix = ROLE_PREFIX[role]
    runs = sorted(
        path for path in settings.runs_dir.glob(f"{prefix}*{split}-*") if (path / "calls.jsonl").exists()
    )
    if dataset:
        runs = [path for path in runs if f"-{dataset}-" in path.name]
    if retriever:
        narrowed = [path for path in runs if f"-{retriever}-" in path.name]
        runs = narrowed or runs
    if not runs:
        raise FileNotFoundError(
            f"no Block A log for {role} {split} dataset={dataset} under {settings.runs_dir}"
        )
    return JsonlLogger(runs[-1].name, settings).read()


def reused_rows(role: str, split: str, items: list[DecisionItem], run_id: str,
                settings: Settings | None = None, dataset: str | None = None,
                retriever: str | None = None) -> list[CallLog]:
    wanted = {item.example_id for item in items}
    rows = []
    for row in source_logs(role, split, settings, dataset=dataset, retriever=retriever):
        if row.warmup or row.example_id not in wanted or not row.valid_output:
            continue
        copied = row.model_copy(update={"run_id": run_id, "test_block": "B", "variant": "V1"})
        rows.append(copied)
    return rows

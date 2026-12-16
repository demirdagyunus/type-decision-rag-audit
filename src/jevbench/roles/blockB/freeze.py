"""Freeze the Block B A1/A2 query ids so the subset no longer depends on the sampler.

The first Block B run (2026-10-20) used 30 queries per role. The roadmap grows A1 and A2
to 100: the 30 logged queries are kept as they are (their ids are read from that run's
log, since the A1 split was not reproducible before the `_key` fix) and the rest are drawn
with the Block B seed from queries no dev run touched. The ids are written to
`data/subsets/blockB_test.json`, which `subset.py` then reads; the file is the record of
which items the paper scores.
"""

import json
from pathlib import Path

from jevbench.engine.budget import block_b_config
from jevbench.engine.types import DecisionItem
from jevbench.settings import Settings, get_settings

ROLES = ("a1_rerank", "a2_filter")


def ids_path(settings: Settings) -> Path:
    return settings.data_dir / "subsets" / "blockB_test.json"


def frozen_ids(role: str, settings: Settings | None = None) -> list[str] | None:
    path = ids_path(settings or get_settings())
    if not path.exists():
        return None
    return json.loads(path.read_text()).get(role, {}).get("query_ids")


def _logged_queries(pattern: str, settings: Settings) -> list[str]:
    """Query ids in first-seen order across the run directories matching `pattern`."""
    seen: dict[str, None] = {}
    for run in sorted(settings.runs_dir.glob(pattern)):
        path = run / "calls.jsonl"
        if not path.exists():
            continue
        for line in path.open():
            row = json.loads(line)
            if row.get("warmup"):
                continue
            seen.setdefault(row["example_id"].split("::")[0], None)
    return list(seen)


def _draw(pool: list[str], count: int, seed: int) -> list[str]:
    from jevbench.roles.blockB.subset import _take

    stubs = [DecisionItem(example_id=qid, dataset="", state=None, gold=None) for qid in sorted(pool)]
    return [item.example_id for item in _take(stubs, count, seed)]


def _pool(role: str) -> list[str]:
    if role == "a1_rerank":
        from jevbench.retrieval.candidates import load_candidates

        spec = block_b_config()["subset"]["a1_rerank"]
        return [ex.query.query_id for ex in load_candidates(spec["dataset"], spec["retriever"])]
    from jevbench.roles.a2_filter.items import to_items
    from jevbench.roles.a2_filter.run import load_split

    return sorted({item.meta["query_id"] for item in to_items(load_split("test", None))})


def _dev_queries(role: str, settings: Settings) -> set[str]:
    if role == "a1_rerank":
        spec = block_b_config()["subset"]["a1_rerank"]
        return set(_logged_queries(f"a1_rerank-{spec['dataset']}-*-dev-*", settings))
    return set(_logged_queries("a2_filter-dev-*", settings))


def freeze(total: int = 100, settings: Settings | None = None, force: bool = False) -> dict:
    settings = settings or get_settings()
    path = ids_path(settings)
    if path.exists() and not force:
        raise FileExistsError(f"{path} exists; pass force to rewrite it")
    seed = block_b_config()["seed"]
    out: dict = {"seed": seed, "total": total}
    for role in ROLES:
        anchor = _logged_queries(f"b_{role}-test-*", settings)
        dev = _dev_queries(role, settings)
        pool = [qid for qid in _pool(role) if qid not in set(anchor) and qid not in dev]
        added = _draw(pool, total - len(anchor), seed)
        out[role] = {
            "anchor_count": len(anchor),
            "anchor_source": sorted(p.name for p in settings.runs_dir.glob(f"b_{role}-test-*")),
            "excluded_dev_queries": len(dev),
            "eligible_pool": len(pool),
            "query_ids": [*anchor, *added],
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n")
    return out

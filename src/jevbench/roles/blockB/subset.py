"""The fixed Block B subset, drawn from the Block A test splits.

Every model sees the same items. `fraction` takes a seeded nested slice of that subset,
so a model run at 0.25 is scored on items every full-subset model was also scored on.
"""

from pathlib import Path

import numpy as np

from jevbench.config import role_config
from jevbench.data.hotpotqa import load_hotpotqa
from jevbench.data.nq_open import load_nq_open
from jevbench.data.sampling import split_dev_test
from jevbench.data.squad_v2 import load_squad_v2
from jevbench.engine.budget import block_b_config
from jevbench.engine.types import DecisionItem
from jevbench.roles.a1_rerank.items import to_items as rerank_items
from jevbench.roles.a2_filter.items import to_items as filter_items
from jevbench.roles.a2_filter.run import load_split as load_filter_split
from jevbench.roles.a3_routing.closed_book import label_needs_retrieval
from jevbench.roles.a3_routing.items import query_type_items, retrieval_items
from jevbench.roles.a4_abstention.items import hotpot_ablation
from jevbench.roles.a4_abstention.items import to_items as abstention_items
from jevbench.roles.a5_groundedness.items import to_items as groundedness_items
from jevbench.roles.a5_groundedness.run import load_split as load_groundedness_split
from jevbench.roles.blockB.freeze import frozen_ids
from jevbench.settings import Settings, get_settings

ROLES = ("a1_rerank", "a2_filter", "a3a", "a3b", "a4_abstention", "a5_groundedness")

FRACTIONS = {"full": 1.0, "frac25": 0.25, "frac10": 0.10}


def _take(items: list[DecisionItem], count: int, seed: int) -> list[DecisionItem]:
    if count >= len(items):
        return list(items)
    rng = np.random.default_rng(seed)
    indices = sorted(int(i) for i in rng.choice(len(items), size=count, replace=False))
    return [items[i] for i in indices]


def _queries(items: list[DecisionItem], count: int, seed: int) -> list[DecisionItem]:
    """Sample whole queries so a reranking or filtering metric still has all its passages."""
    by_query: dict[str, list[DecisionItem]] = {}
    for item in items:
        by_query.setdefault(item.meta["query_id"], []).append(item)
    keys = sorted(by_query)
    chosen = _take(
        [DecisionItem(example_id=key, dataset="", state=None, gold=None) for key in keys], count, seed,
    )
    return [item for key in (c.example_id for c in chosen) for item in by_query[key]]


def _a1(split: str, cfg: dict) -> list[DecisionItem]:
    from jevbench.roles.a1_rerank.run import _examples

    spec = cfg["subset"]["a1_rerank"]
    frozen = frozen_ids("a1_rerank") if split == "test" else None
    if frozen:
        from jevbench.retrieval.candidates import load_candidates

        examples = load_candidates(spec["dataset"], spec["retriever"], query_ids=set(frozen))
        sampled = _in_order(rerank_items(examples), frozen[:spec["queries"]])
    else:
        examples = _examples(spec["dataset"], spec["retriever"], split, None)
        sampled = _queries(rerank_items(examples), spec["queries"], cfg["seed"])
    return [item for item in sampled if int(item.meta["first_stage_rank"]) <= spec["top_k"]]


def _a2(split: str, cfg: dict) -> list[DecisionItem]:
    questions = cfg["subset"]["a2_filter"]["questions"]
    items = filter_items(load_filter_split(split, None))
    frozen = frozen_ids("a2_filter") if split == "test" else None
    if frozen:
        return _in_order(items, frozen[:questions])
    return _queries(items, questions, cfg["seed"])


def _in_order(items: list[DecisionItem], query_ids: list[str]) -> list[DecisionItem]:
    """Every item of the frozen queries, grouped by query in the frozen order."""
    by_query: dict[str, list[DecisionItem]] = {}
    for item in items:
        by_query.setdefault(item.meta["query_id"], []).append(item)
    missing = [qid for qid in query_ids if qid not in by_query]
    if missing:
        raise KeyError(f"frozen query ids not in the data: {missing[:5]}")
    return [item for qid in query_ids for item in by_query[qid]]


async def _a3a(split: str, cfg: dict, settings: Settings) -> list[DecisionItem]:
    role_cfg = role_config("a3_routing")
    dev, test = split_dev_test(load_nq_open("validation"), role_cfg["dev_size"], role_cfg["test_size"],
                               seed=role_cfg["seed"])
    examples = _take(dev if split == "dev" else test, cfg["subset"]["a3a"]["questions"], cfg["seed"])
    labels = await label_needs_retrieval(examples, role_cfg["closed_book_model"], settings)
    return retrieval_items(examples, labels)


def _a3b(split: str, cfg: dict) -> list[DecisionItem]:
    role_cfg = role_config("a3_routing")
    per_class = cfg["subset"]["a3b"]["per_class"]
    simple_dev, simple_test = split_dev_test(
        load_nq_open("validation"), role_cfg["dev_size"] // 2, role_cfg["a3b_per_class"], seed=role_cfg["seed"])
    multi_dev, multi_test = split_dev_test(
        load_hotpotqa("validation"), role_cfg["dev_size"] // 2, role_cfg["a3b_per_class"], seed=role_cfg["seed"])
    simple = _take(simple_dev if split == "dev" else simple_test, per_class, cfg["seed"])
    multi = _take(multi_dev if split == "dev" else multi_test, per_class, cfg["seed"])
    return [*query_type_items(simple, "simple"), *query_type_items(multi, "multi_hop")]


def _a4(split: str, cfg: dict) -> list[DecisionItem]:
    role_cfg = role_config("a4_abstention")
    spec = cfg["subset"]["a4_abstention"]
    squad_dev, squad_test = split_dev_test(
        load_squad_v2("validation"), role_cfg["dev_size"], role_cfg["test_size"], seed=role_cfg["seed"],
        stratum_of=lambda ex: "unanswerable" if not ex.answerable else "answerable")
    squad = _take(squad_dev if split == "dev" else squad_test, spec["squad"], cfg["seed"])

    hotpot_dev, hotpot_test = split_dev_test(
        load_hotpotqa("validation"), role_cfg["dev_size"] // 2, role_cfg["hotpot_ablation_per_class"],
        seed=role_cfg["seed"])
    hotpot_examples = _take(hotpot_dev if split == "dev" else hotpot_test, spec["hotpot"] // 2, cfg["seed"])
    return [*abstention_items(squad), *abstention_items(hotpot_ablation(hotpot_examples))]


def _a5(split: str, cfg: dict, source_dir: Path | None, settings: Settings) -> list[DecisionItem]:
    if source_dir is None:
        raise ValueError("a5 needs the RAGTruth directory")
    role_cfg = role_config("a5_groundedness")
    examples = load_groundedness_split(source_dir, split, None, settings)
    sampled = _take(examples, cfg["subset"]["a5_groundedness"]["answers"], cfg["seed"])
    return groundedness_items(sampled, fanout=role_cfg["fanout"])


async def load_subset(
    role: str,
    split: str = "test",
    fraction: float = 1.0,
    source_dir: Path | None = None,
    settings: Settings | None = None,
) -> list[DecisionItem]:
    """Items for one role. `fraction` < 1 returns a seeded nested slice."""
    cfg = block_b_config()
    settings = settings or get_settings()
    if role == "a1_rerank":
        items = _a1(split, cfg)
    elif role == "a2_filter":
        items = _a2(split, cfg)
    elif role == "a3a":
        items = await _a3a(split, cfg, settings)
    elif role == "a3b":
        items = _a3b(split, cfg)
    elif role == "a4_abstention":
        items = _a4(split, cfg)
    elif role == "a5_groundedness":
        items = _a5(split, cfg, source_dir, settings)
    else:
        raise ValueError(f"unknown role {role!r}")

    if fraction >= 1.0:
        return items
    count = max(1, round(len(items) * fraction))
    return _take(items, count, cfg["seed"])


def model_entry(model: str) -> dict:
    cfg = block_b_config()
    if model == cfg["jev"]["id"]:
        return cfg["jev"]
    return next(entry for entry in [*cfg["models"], *decision_entries(cfg)] if entry["id"] == model)


def decision_entries(cfg: dict) -> list[dict]:
    """Models served by the Decisions API besides Jev (Clef), from `decision_models`."""
    return list(cfg.get("decision_models") or [])


def is_decision_model(model: str, cfg: dict | None = None) -> bool:
    """True for Jev and every Decisions API model; these share one runner and client."""
    cfg = cfg or block_b_config()
    return model == cfg["jev"]["id"] or any(e["id"] == model for e in decision_entries(cfg))


def fraction_for(model: str, variant: str) -> float:
    entry = model_entry(model)
    variants = entry.get("variants", {})
    if variant not in variants:
        raise ValueError(f"{model} has no {variant} in the Block B matrix")
    return float(variants[variant])

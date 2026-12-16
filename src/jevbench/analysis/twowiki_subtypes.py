"""Roadmap Faz 2: the 2Wiki P0 → P4 EM loss broken down by question type.

For each 2Wiki type (comparison, compositional, inference, bridge_comparison) and each
generator: EM of P0 (all 10 passages) and P4 (Jev rerank + filter), the paired ΔEM with a
bootstrap 95% CI, and how often the P4 context still holds every supporting passage. The
P4 context is rebuilt from the logged filter rows (P(needed) ≥ the dev-chosen filter
threshold over the reranked top-k) and its size checked against the P5 abstain rows,
which log the size of the same context. P4o
(Clef in the Jev slots) is added when its logs exist. Answerable questions only.

Run: uv run python -m jevbench.analysis.twowiki_subtypes [--tag a13f14]

With `--tag`, P4 and P5 are read from their tagged reruns (for example `a13f14`) and the
filter threshold comes from the tag (see `analysis.blockC.apply_tag`); P0 and P4o stay
untagged. Output goes to `twowiki_subtypes_<tag>.{json,md}`.
"""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockC.run import suite_config
from jevbench.settings import Settings, get_settings

PREFIX = "cx_2wiki_"
TYPES = ("comparison", "compositional", "inference", "bridge_comparison")
BOOT = 2000


TAGGED = ("P4", "P5")


def _rows(settings: Settings, pipeline: str, size: str, tag: str = "") -> list:
    infix = f"{tag}_" if tag and pipeline in TAGGED else ""
    paths = sorted(settings.runs_dir.glob(f"{PREFIX}{infix}{pipeline}-{size}-*/calls.jsonl"))
    return JsonlLogger(paths[-1].parent.name, settings).read() if paths else []


def traces(settings: Settings, pipeline: str, size: str, tag: str = "") -> dict[str, dict]:
    return {row.example_id: {"em": float(row.meta["em"]), "type": row.stratum,
                             "tokens": row.meta.get("context_tokens")}
            for row in _rows(settings, pipeline, size, tag)
            if row.role == "trace" and row.meta.get("answerable")}


def gold_kept(settings: Settings, pipeline: str, threshold: float,
              top_k: int, tag: str = "") -> tuple[dict[str, bool], dict[str, int]]:
    """Whether the rebuilt filtered context keeps every supporting passage, per question."""
    rows = []
    for size in ("small", "large"):
        rows = _rows(settings, pipeline, size, tag)
        if rows:
            break
    ranked: dict[str, list[tuple[float, str]]] = defaultdict(list)
    needed: dict[str, dict[str, tuple[float | None, bool]]] = defaultdict(dict)
    for row in rows:
        if "::" not in row.example_id:
            continue
        qid, doc = row.example_id.split("::", 1)
        if row.role == "rerank":
            score = row.meta.get("combined_score", row.meta.get("score"))
            ranked[qid].append((float(score) if score is not None and row.valid_output else float("-inf"), doc))
        elif row.role == "filter":
            prob = row.meta.get("positive_prob") if row.valid_output else None
            needed[qid][doc] = (prob, bool(row.gold_label))
    out: dict[str, bool] = {}
    sizes: dict[str, int] = {}
    for qid, docs in needed.items():
        order = sorted(ranked[qid], key=lambda pair: -pair[0])
        head = {doc for _, doc in order[:top_k]} if order else set(docs)
        gold = [doc for doc, (_, is_gold) in docs.items() if is_gold]
        kept = {doc for doc, (prob, _) in docs.items() if doc in head and prob is not None and prob >= threshold}
        out[qid] = all(doc in kept for doc in gold) if gold else True
        sizes[qid] = len(kept)
    return out, sizes


def logged_sizes(settings: Settings, tag: str = "") -> dict[str, int]:
    """Context sizes P5 logged on its abstain rows; P5 sees the P4 context."""
    return {row.example_id: int(row.meta["n_passages"]) for size in ("small", "large")
            for row in _rows(settings, "P5", size, tag) if row.role == "abstain" and "n_passages" in row.meta}


def _ci(diffs: np.ndarray, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = [diffs[rng.integers(0, len(diffs), len(diffs))].mean() for _ in range(BOOT)]
    low, high = np.percentile(means, [2.5, 97.5])
    return float(low), float(high)


def breakdown(settings: Settings | None = None, tag: str = "") -> dict:
    settings = settings or get_settings()
    cfg = suite_config("2wiki", settings)
    if tag:
        from jevbench.analysis.blockC import apply_tag
        cfg = apply_tag(cfg, tag, "2wiki", settings)
    threshold, top_k = float(cfg["thresholds"]["filter"]), int(cfg["context_top_k"]["reranked"])
    p4o_threshold = float(suite_config("2wiki", settings)["thresholds"]["filter"])
    rebuilt = {"P4": gold_kept(settings, "P4", threshold, top_k, tag),
               "P4o": gold_kept(settings, "P4o", p4o_threshold, top_k)}
    kept = {name: value[0] for name, value in rebuilt.items()}
    logged = logged_sizes(settings, tag)
    mismatched = sum(1 for qid, n in rebuilt["P4"][1].items() if qid in logged and logged[qid] != n)
    out: dict = {"tag": tag, "filter_threshold": threshold, "p4o_filter_threshold": p4o_threshold,
                 "top_k": top_k, "filter_prompt": cfg.get("filter_prompt"),
                 "p4_context_check": {"compared": sum(q in logged for q in rebuilt["P4"][1]),
                                      "mismatched": mismatched},
                 "generators": {}}
    for size in ("small", "large"):
        p0 = traces(settings, "P0", size)
        block: dict = {}
        for name in ("P4", "P4o"):
            other = traces(settings, name, size, tag if name == "P4" else "")
            if not other:
                continue
            per_type: dict = {}
            for kind in (*TYPES, "all"):
                ids = sorted(i for i in set(p0) & set(other) if kind == "all" or p0[i]["type"] == kind)
                if not ids:
                    continue
                diffs = np.array([other[i]["em"] - p0[i]["em"] for i in ids])
                gold = [kept[name][i] for i in ids if i in kept[name]]
                lost = [i for i in ids if i in kept[name] and not kept[name][i]]
                per_type[kind] = {
                    "n": len(ids),
                    "em_p0": float(np.mean([p0[i]["em"] for i in ids])),
                    "em_pipeline": float(np.mean([other[i]["em"] for i in ids])),
                    "delta_em": float(diffs.mean()), "delta_em_ci95": _ci(diffs),
                    "all_gold_kept": float(np.mean(gold)) if gold else None,
                    # EM of P4 where a supporting passage was filtered out vs where all were kept.
                    "em_when_gold_lost": float(np.mean([other[i]["em"] for i in lost])) if lost else None,
                    "em_p0_when_gold_lost": float(np.mean([p0[i]["em"] for i in lost])) if lost else None,
                    "gold_lost_n": len(lost),
                }
            block[name] = per_type
        out["generators"][size] = block
    return out


def _markdown(data: dict) -> str:
    lines = [
        "# 2Wiki: P0 → P4 by question type", "",
        f"P4 = Jev rerank (top-{data['top_k']}) + Jev filter ({data['filter_prompt']} prompt, "
        f"P(needed) ≥ {data['filter_threshold']:g}"
        + (f", tag {data['tag']}" if data.get("tag") else "")
        + f"); P4o = Clef-Flash in the Jev slots at P(needed) ≥ {data['p4o_filter_threshold']:g}. Answerable questions "
        "only. ΔEM is pipeline minus P0 on the same questions, 95% bootstrap CI. `all gold kept` is the "
        "share whose filtered context still has every supporting passage. The last two columns are EM "
        "on the questions that lost a supporting passage, for the pipeline and for P0.", "",
    ]
    for size, block in data["generators"].items():
        for name, per_type in block.items():
            lines += [f"## {name}, G-{size}", "",
                      "| type | n | EM P0 | EM | ΔEM [95% CI] | all gold kept | lost n | EM lost | EM P0 lost |",
                      "|---|---:|---:|---:|---|---:|---:|---:|---:|"]
            for kind, v in per_type.items():
                lo, hi = v["delta_em_ci95"]
                gold = "—" if v["all_gold_kept"] is None else f"{v['all_gold_kept']:.1%}"
                lost = "—" if v["em_when_gold_lost"] is None else f"{v['em_when_gold_lost']:.3f}"
                lost0 = "—" if v["em_p0_when_gold_lost"] is None else f"{v['em_p0_when_gold_lost']:.3f}"
                lines.append(f"| {kind} | {v['n']} | {v['em_p0']:.3f} | {v['em_pipeline']:.3f} | "
                             f"{v['delta_em']:+.3f} [{lo:+.3f}, {hi:+.3f}] | {gold} | {v['gold_lost_n']} | "
                             f"{lost} | {lost0} |")
            lines.append("")
    return "\n".join(lines) + "\n"


def main(settings: Settings | None = None, tag: str = "") -> Path:
    settings = settings or get_settings()
    out = settings.results_dir / "faz2"
    out.mkdir(parents=True, exist_ok=True)
    data = breakdown(settings, tag)
    stem = f"twowiki_subtypes_{tag}" if tag else "twowiki_subtypes"
    (out / f"{stem}.json").write_text(json.dumps(data, indent=2) + "\n")
    path = out / f"{stem}.md"
    path.write_text(_markdown(data))
    return path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="2Wiki P0 → P4 by question type")
    parser.add_argument("--tag", default="")
    print(main(tag=parser.parse_args().tag))

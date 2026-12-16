"""Roadmap 1.1 summary: Jev against the open decision model (Clef) in Block B and Block C.

Block B: A1/A2 quality of Jev, Clef-Flash and Clef 27B, read from results/blockB/comparisons.json
(`jevbench b report` writes it). Block C: P3/P4 (Jev) against P3o/P4o (Clef-Flash) with
G-large on the three test sets: EM with a paired bootstrap CI of the difference, API cost per
1k queries from the logged `usage.cost`, decision-stage cost alone, and the share of answerable
questions whose context keeps every supporting passage.

Run: uv run python -m jevbench.analysis.open_baseline
"""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from jevbench.engine.budget import block_c_config
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockC.run import suite_config
from jevbench.settings import Settings, get_settings

TEST_SETS = {"original": "c_", "hotpotqa": "cx_hotpotqa_", "2wiki": "cx_2wiki_"}
PAIRS = (("P3", "P3o"), ("P4", "P4o"))
DECISION_ROLES = ("rerank", "rerank_bridge", "filter")
BOOT = 2000


def _rows(settings: Settings, prefix: str, pipeline: str, size: str = "large") -> list:
    paths = sorted(settings.runs_dir.glob(f"{prefix}{pipeline}-{size}-*/calls.jsonl"))
    return JsonlLogger(paths[-1].parent.name, settings).read() if paths else []


def _cfg(name: str, settings: Settings) -> dict:
    return block_c_config() if name == "original" else suite_config(name, settings)


def pipeline_stats(rows: list, threshold: float, top_k: int, filtered: bool) -> dict:
    traces = {r.example_id: r for r in rows if r.role == "trace"}
    stage_cost: dict[str, float] = defaultdict(float)
    for row in rows:
        if row.role in DECISION_ROLES:
            # Stage rows that a cached clone copies still carry the cost of running that stage.
            stage_cost[row.example_id.split("::")[0]] += row.cost_usd
    ranked: dict[str, list[tuple[float, str, bool]]] = defaultdict(list)
    needed: dict[str, dict[str, float | None]] = defaultdict(dict)
    for row in rows:
        if "::" not in row.example_id:
            continue
        qid, doc = row.example_id.split("::", 1)
        if row.role == "rerank":
            score = row.meta.get("combined_score", row.meta.get("score"))
            ranked[qid].append((float(score) if score is not None and row.valid_output else float("-inf"),
                                doc, bool(row.gold_label)))
        elif row.role == "filter":
            needed[qid][doc] = row.meta.get("positive_prob") if row.valid_output else None
    kept_all = {}
    for qid, docs in ranked.items():
        order = sorted(docs, key=lambda d: -d[0])[:top_k]
        kept = [(doc, gold) for _, doc, gold in order
                if not filtered or ((needed[qid].get(doc) or 0.0) >= threshold)]
        gold_total = sum(gold for _, _, gold in docs)
        kept_all[qid] = sum(gold for _, gold in kept) == gold_total
    answerable = [qid for qid, t in traces.items() if t.meta.get("answerable")]
    invalid = sum(1 for r in rows if r.role in DECISION_ROLES and not r.valid_output)
    decisions = sum(1 for r in rows if r.role in DECISION_ROLES)
    return {
        "queries": len(traces),
        "em_by_id": {qid: float(traces[qid].meta["em"]) for qid in answerable},
        "em": float(np.mean([traces[q].meta["em"] for q in answerable])) if answerable else None,
        "api_per_1k": sum(float(t.meta.get("api_cost_usd", 0.0)) for t in traces.values()) / len(traces) * 1000
        if traces else None,
        "decision_per_1k": sum(stage_cost[q] for q in traces) / len(traces) * 1000 if traces else None,
        "all_gold_kept": float(np.mean([kept_all[q] for q in answerable if q in kept_all]))
        if answerable else None,
        "context_tokens": float(np.mean([t.meta.get("context_tokens", 0) for t in traces.values()]))
        if traces else None,
        "decision_invalid_rate": invalid / decisions if decisions else None,
        "providers": sorted({r.provider_served for r in rows if r.role in DECISION_ROLES and r.provider_served}),
    }


def _paired(a: dict[str, float], b: dict[str, float], seed: int = 42) -> dict:
    ids = sorted(set(a) & set(b))
    diffs = np.array([b[i] - a[i] for i in ids])
    rng = np.random.default_rng(seed)
    means = [diffs[rng.integers(0, len(diffs), len(diffs))].mean() for _ in range(BOOT)]
    low, high = np.percentile(means, [2.5, 97.5])
    return {"n": len(ids), "delta": float(diffs.mean()), "ci95": [float(low), float(high)]}


def block_c(settings: Settings) -> dict:
    out: dict = {}
    for name, prefix in TEST_SETS.items():
        cfg = _cfg(name, settings)
        threshold, top_k = float(cfg["thresholds"]["filter"]), int(cfg["context_top_k"]["reranked"])
        block: dict = {}
        for jev, open_ in PAIRS:
            left = _rows(settings, prefix, jev)
            right = _rows(settings, prefix, open_)
            if not left or not right:
                continue
            filtered = jev == "P4"
            a = pipeline_stats(left, threshold, top_k, filtered)
            b = pipeline_stats(right, threshold, top_k, filtered)
            block[f"{jev}_vs_{open_}"] = {
                "jev": {k: v for k, v in a.items() if k != "em_by_id"},
                "open": {k: v for k, v in b.items() if k != "em_by_id"},
                "em_open_minus_jev": _paired(a["em_by_id"], b["em_by_id"]),
            }
        out[name] = block
    return out


def filter_separation(settings: Settings) -> dict:
    """Threshold-free view of the filter: AUROC of P(needed) for supporting vs other passages.

    Answerable questions only. P4-open uses Jev's threshold by design (roadmap 1.1); this
    shows whether a collapse comes from Clef's probability scale or from its ranking.
    """
    from sklearn.metrics import roc_auc_score

    out: dict = {}
    for name, prefix in TEST_SETS.items():
        for pipeline in ("P4", "P4o"):
            rows = [r for r in _rows(settings, prefix, pipeline) if r.role == "filter"
                    and "#no-gold" not in r.example_id and r.valid_output
                    and r.meta.get("positive_prob") is not None]
            if not rows:
                continue
            gold = np.array([bool(r.gold_label) for r in rows])
            prob = np.array([float(r.meta["positive_prob"]) for r in rows])
            out[f"{name}/{pipeline}"] = {
                "passages": len(rows), "auroc": float(roc_auc_score(gold, prob)),
                "median_p_gold": float(np.median(prob[gold])), "median_p_other": float(np.median(prob[~gold])),
                "gold_at_or_above_0_5": float((prob[gold] >= 0.5).mean()),
            }
    return out


def block_b(settings: Settings) -> dict:
    path = settings.results_dir / "blockB" / "comparisons.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    keep = ("typesafe/jev-1.14", "cloudflare/clef-flash", "cloudflare/clef")
    out = {}
    for role in ("a1_rerank", "a2_filter"):
        quality = data.get(role, {}).get("quality", {})
        versus = {c["model"]: c for c in data.get(role, {}).get("vs_jev", [])}
        out[role] = {m: {**quality[m], "vs_jev": versus.get(m)} for m in keep if m in quality}
    return out


def _markdown(data: dict) -> str:
    lines = ["# Open decision-model baseline (roadmap 1.1)", "",
             "## Block B (100 units)", "",
             "| role | model | quality [95% CI] | $/1k | Δ vs Jev [95% CI] | verdict | Holm p |",
             "|---|---|---|---:|---|---|---:|"]
    for role, models in data["block_b"].items():
        for model, v in models.items():
            ci = v.get("ci95") or [None, None]
            ci_text = f"[{ci[0]:.3f}, {ci[1]:.3f}]" if ci[0] is not None else ""
            vs = v.get("vs_jev")
            delta = f"{vs['diff']:+.3f} [{vs['low95']:+.3f}, {vs['high95']:+.3f}]" if vs else "—"
            lines.append(f"| {role} | {model} | {v['quality']:.3f} {ci_text} | {v['cost_per_1k']:.4f} | {delta} | "
                         f"{vs['verdict'] if vs else 'reference'} | {vs['p_holm']:.3f} |" if vs else
                         f"| {role} | {model} | {v['quality']:.3f} {ci_text} | {v['cost_per_1k']:.4f} | — | "
                         "reference | — |")
    lines += ["", "## Block C, G-large", "",
              "| test set | pair | EM Jev | EM open | ΔEM open−Jev [95% CI] | all gold kept Jev / open | "
              "decision $/1k Jev / open | API $/1k Jev / open | ctx tokens Jev / open | open invalid |",
              "|---|---|---:|---:|---|---|---|---|---|---:|"]
    for name, block in data["block_c"].items():
        for pair, v in block.items():
            j, o, d = v["jev"], v["open"], v["em_open_minus_jev"]
            lines.append(
                f"| {name} | {pair.replace('P3o', 'P3-open').replace('P4o', 'P4-open')} | {j['em']:.3f} | "
                f"{o['em']:.3f} | {d['delta']:+.3f} [{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}] | "
                f"{j['all_gold_kept']:.1%} / {o['all_gold_kept']:.1%} | "
                f"{j['decision_per_1k']:.3f} / {o['decision_per_1k']:.3f} | "
                f"{j['api_per_1k']:.2f} / {o['api_per_1k']:.2f} | "
                f"{j['context_tokens']:.0f} / {o['context_tokens']:.0f} | {o['decision_invalid_rate']:.1%} |")
    lines += ["", "## Filter separation (threshold-free)", "",
              "AUROC of P(needed) for supporting vs other passages, answerable questions. The original set "
              "uses the standard filter prompt, the expansion sets the bridge prompt.", "",
              "| set / pipeline | passages | AUROC | median P gold | median P other | gold with P ≥ 0.5 |",
              "|---|---:|---:|---:|---:|---:|"]
    for key, v in data["filter_separation"].items():
        lines.append(f"| {key.replace('P4o', 'P4-open')} | {v['passages']} | {v['auroc']:.3f} | "
                     f"{v['median_p_gold']:.3f} | {v['median_p_other']:.3f} | {v['gold_at_or_above_0_5']:.1%} |")
    return "\n".join(lines) + "\n"


def main(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    out = settings.results_dir / "faz1"
    out.mkdir(parents=True, exist_ok=True)
    data = {"block_b": block_b(settings), "block_c": block_c(settings),
            "filter_separation": filter_separation(settings)}
    (out / "open_baseline.json").write_text(json.dumps(data, indent=2) + "\n")
    path = out / "open_baseline.md"
    path.write_text(_markdown(data))
    return path


if __name__ == "__main__":
    print(main())

"""Roadmap 1.5: can surface features alone tell gold-removed questions from answerable ones?

RINSE (Chen et al., 2026) warns that unanswerable items built by deleting the gold
passages can leak their label through surface cues. This trains a logistic regression on
surface features only and reports cross-validated AUROC for answerable vs gold-removed,
next to Jev's own sufficiency AUROC on the same items.

Two settings per dataset:
  pool  the full candidate pool, as the A4 ablation and the Block C reranker see it
        (10 passages when answerable, 10 minus the gold ones when removed).
  p5    the context Jev's abstain decision actually saw in P5: the reranked top-k that
        passed the filter, rebuilt from the P5 log and checked against its n_passages.

Feature groups. `count` and `length` are pure construction artifacts. `overlap` and
`tfidf` measure how much of the question the context covers; losing the gold passages
lowers them by design, so a high AUROC there is partly the real signal, not only a leak.
Folds group a question with its gold-removed copy. No API calls.
"""

import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from jevbench.data.types import Passage, QAExample
from jevbench.roles.blockC.queries import suite_examples
from jevbench.settings import Settings, get_settings

GROUPS = {
    "count": ["n_passages"],
    "length": ["context_chars", "mean_passage_chars"],
    "overlap": ["q_coverage", "max_passage_coverage", "mean_passage_coverage"],
    "tfidf": ["tfidf_max", "tfidf_mean", "tfidf_concat"],
}
SETS = {
    "count": ["count"],
    "length": ["length"],
    "count+length (artifacts only)": ["count", "length"],
    "overlap": ["overlap"],
    "tfidf": ["tfidf"],
    "all surface": ["count", "length", "overlap", "tfidf"],
}
TOKEN = re.compile(r"[a-z0-9]+")


def _content_tokens(text: str) -> set[str]:
    return {t for t in TOKEN.findall(text.lower()) if t not in ENGLISH_STOP_WORDS and len(t) > 1}


def _passage_text(p: Passage) -> str:
    return f"{p.title} {p.text}".strip()


def features(question: str, passages: list[Passage], vectorizer: TfidfVectorizer) -> dict[str, float]:
    q = _content_tokens(question)
    texts = [_passage_text(p) for p in passages]
    per = [len(q & _content_tokens(t)) / len(q) if q else 0.0 for t in texts]
    all_tokens = set().union(*(_content_tokens(t) for t in texts)) if texts else set()
    if texts:
        qv = vectorizer.transform([question])
        pv = vectorizer.transform(texts)
        sims = (pv @ qv.T).toarray().ravel()
        concat = float((vectorizer.transform([" ".join(texts)]) @ qv.T).toarray()[0, 0])
    else:
        sims, concat = np.zeros(1), 0.0
    return {
        "n_passages": float(len(passages)),
        "context_chars": float(sum(len(t) for t in texts)),
        "mean_passage_chars": float(np.mean([len(t) for t in texts])) if texts else 0.0,
        "q_coverage": len(q & all_tokens) / len(q) if q else 0.0,
        "max_passage_coverage": max(per) if per else 0.0,
        "mean_passage_coverage": float(np.mean(per)) if per else 0.0,
        "tfidf_max": float(sims.max()),
        "tfidf_mean": float(sims.mean()),
        "tfidf_concat": concat,
    }


def _base_id(example_id: str) -> str:
    return example_id.split("#no-gold")[0]


def _p5_contexts(dataset: str, examples: list[QAExample], settings: Settings) -> dict[str, dict]:
    """Passages that reached the abstain call in P5-small, plus Jev's P(sufficient)."""
    runs = sorted(settings.runs_dir.glob(f"cx_{dataset}_P5-small-*"))
    if not runs:
        return {}
    chosen = json.loads((settings.results_dir / "blockC" / f"calibration_{dataset}.json").read_text())["chosen"]
    threshold = float(chosen["filter"])
    kept: dict[str, list[str]] = {}
    abstain: dict[str, dict] = {}
    for line in (runs[-1] / "calls.jsonl").open():
        row = json.loads(line)
        if row.get("warmup"):
            continue
        qid = row["meta"].get("question_id", row["example_id"])
        if row["role"] == "filter":
            prob = row["meta"].get("positive_prob")
            kept.setdefault(qid, [])
            if row["valid_output"] and prob is not None and prob >= threshold:
                kept[qid].append(row["meta"]["doc_id"])
        elif row["role"] == "abstain":
            abstain[qid] = row
    by_id = {ex.example_id: ex for ex in examples}
    out = {}
    for qid, row in abstain.items():
        ex = by_id.get(qid)
        if ex is None:
            continue
        passages = {p.doc_id: p for p in ex.passages}
        ctx = [passages[d] for d in kept.get(qid, []) if d in passages]
        out[qid] = {
            "passages": ctx,
            "logged_n": row["meta"].get("n_passages"),
            "jev_prob": row["meta"].get("positive_prob") if row["valid_output"] else None,
        }
    return out


def _cv_auroc(X: np.ndarray, y: np.ndarray, groups: np.ndarray, folds: int = 5) -> float:
    scores = np.zeros(len(y))
    for train, test in GroupKFold(n_splits=folds).split(X, y, groups):
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        model.fit(X[train], y[train])
        scores[test] = model.predict_proba(X[test])[:, 1]
    return float(roc_auc_score(y, scores))


def _bootstrap_ci(y: np.ndarray, s: np.ndarray, groups: np.ndarray, n: int = 1000, seed: int = 42):
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    idx_of = {g: np.where(groups == g)[0] for g in uniq}
    vals = []
    for _ in range(n):
        pick = np.concatenate([idx_of[g] for g in rng.choice(uniq, len(uniq))])
        if len(set(y[pick])) < 2:
            continue
        vals.append(roc_auc_score(y[pick], s[pick]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def analyse(dataset: str, settings: Settings) -> dict:
    examples = suite_examples(dataset, "test")
    vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    vectorizer.fit([ex.question for ex in examples] + [_passage_text(p) for ex in examples for p in ex.passages])

    result: dict = {"dataset": dataset, "settings": {}}
    p5 = _p5_contexts(dataset, examples, settings)
    contexts = {
        "pool": {ex.example_id: {"passages": ex.passages, "jev_prob": None} for ex in examples},
    }
    if p5:
        contexts["p5"] = p5
        mismatched = sum(1 for v in p5.values()
                         if v["logged_n"] is not None and v["logged_n"] != len(v["passages"]))
        result["p5_reconstruction_mismatches"] = mismatched

    for name, ctx in contexts.items():
        rows = [(ex, ctx[ex.example_id]) for ex in examples if ex.example_id in ctx]
        feats = [features(ex.question, c["passages"], vectorizer) for ex, c in rows]
        y = np.array([bool(ex.answerable) for ex, _ in rows], dtype=int)
        groups = np.array([_base_id(ex.example_id) for ex, _ in rows])
        entry: dict = {"n": len(rows), "answerable": int(y.sum()), "gold_removed": int((1 - y).sum()),
                       "feature_means": {}, "auroc": {}}
        for key in [k for g in GROUPS.values() for k in g]:
            vals = np.array([f[key] for f in feats])
            entry["feature_means"][key] = {"answerable": float(vals[y == 1].mean()),
                                           "gold_removed": float(vals[y == 0].mean())}
        for label, group_names in SETS.items():
            cols = [k for g in group_names for k in GROUPS[g]]
            X = np.array([[f[c] for c in cols] for f in feats])
            entry["auroc"][label] = _cv_auroc(X, y, groups)
        jev = [(c["jev_prob"], int(bool(ex.answerable)), _base_id(ex.example_id)) for ex, c in rows
               if c.get("jev_prob") is not None]
        if jev:
            s, yy, gg = (np.array(v) for v in zip(*jev))
            entry["jev_sufficiency_auroc"] = float(roc_auc_score(yy, s.astype(float)))
            entry["jev_sufficiency_auroc_ci95"] = _bootstrap_ci(yy.astype(int), s.astype(float), gg)
            entry["jev_n"] = len(jev)
            # Does Jev carry information the surface features do not? (a) Jev's AUROC within
            # strata of equal passage count, pooled over strata weighted by size; (b) CV AUROC
            # of surface + Jev against surface alone.
            have = [i for i, (ex, c) in enumerate(rows) if c.get("jev_prob") is not None]
            counts = np.array([feats[i]["n_passages"] for i in have])
            probs = np.array([float(rows[i][1]["jev_prob"]) for i in have])
            ys = y[have]
            strata, weights = [], []
            for value in np.unique(counts):
                mask = counts == value
                if len(set(ys[mask])) == 2:
                    strata.append(roc_auc_score(ys[mask], probs[mask]))
                    weights.append(mask.sum())
            if strata:
                entry["jev_auroc_within_count"] = float(np.average(strata, weights=weights))
                entry["jev_auroc_within_count_n"] = int(sum(weights))
            cols = [k for g in SETS["all surface"] for k in GROUPS[g]]
            X = np.array([[feats[i][c] for c in cols] for i in have])
            entry["cv_auroc_surface"] = _cv_auroc(X, ys, groups[have])
            entry["cv_auroc_surface_plus_jev"] = _cv_auroc(np.column_stack([X, probs]), ys, groups[have])
        result["settings"][name] = entry
    return result


def verdict(auroc: float) -> str:
    if auroc >= 0.7:
        return "leaks (> 0.7: roadmap rule, weaken abstention claims)"
    if auroc >= 0.6:
        return "weak cue"
    return "near chance"


def write_report(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    out_dir = settings.results_dir / "leakage"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = [analyse(d, settings) for d in ("hotpotqa", "2wiki")]
    (out_dir / "leakage.json").write_text(json.dumps(results, indent=2) + "\n")

    lines = ["# Surface-cue leakage check (roadmap 1.5)", "",
             "Logistic regression on surface features only, 5-fold CV grouped by question "
             "(a question and its gold-removed copy share a fold). AUROC for answerable vs gold-removed. "
             "`count`/`length` are construction artifacts; `overlap`/`tfidf` drop partly because "
             "the evidence is genuinely gone.", ""]
    for res in results:
        lines.append(f"## {res['dataset']}")
        if "p5_reconstruction_mismatches" in res:
            lines.append(f"P5 context rebuilt from the log; passage count differs from the logged "
                         f"`n_passages` for {res['p5_reconstruction_mismatches']} questions.")
        lines.append("")
        for name, entry in res["settings"].items():
            lines.append(f"### {name} (n={entry['n']}, {entry['gold_removed']} gold-removed)")
            lines.append("")
            lines.append("| features | AUROC | reading |")
            lines.append("|---|---|---|")
            for label, value in entry["auroc"].items():
                lines.append(f"| {label} | {value:.3f} | {verdict(value)} |")
            if "jev_sufficiency_auroc" in entry:
                lo, hi = entry["jev_sufficiency_auroc_ci95"]
                lines.append(f"| **Jev P(sufficient)** | **{entry['jev_sufficiency_auroc']:.3f}** "
                             f"[{lo:.3f}, {hi:.3f}] | n={entry['jev_n']} |")
            if "jev_auroc_within_count" in entry:
                lines.append(f"| Jev, within equal passage count | {entry['jev_auroc_within_count']:.3f} | "
                             f"strata with both classes, n={entry['jev_auroc_within_count_n']} |")
            if "cv_auroc_surface_plus_jev" in entry:
                lines.append(f"| all surface + Jev (LR) | {entry['cv_auroc_surface_plus_jev']:.3f} | "
                             f"vs {entry['cv_auroc_surface']:.3f} surface alone |")
            lines.append("")
            lines.append("| feature | answerable | gold-removed |")
            lines.append("|---|---|---|")
            for key, means in entry["feature_means"].items():
                lines.append(f"| {key} | {means['answerable']:.3f} | {means['gold_removed']:.3f} |")
            lines.append("")
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n")
    return path


if __name__ == "__main__":
    print(write_report())

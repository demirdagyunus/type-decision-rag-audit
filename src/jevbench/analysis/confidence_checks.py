"""Checklist items C2 and C1 on the Block B logs (V1, with schema retries), no API calls.

C2 — accuracy among the most confident decisions, per role and model: confidence is the
probability of the chosen label; accuracy is reported over all decisions and over the top
10%, 20% and 50% by confidence. Models whose logged probabilities are a single value (argmax
only) have no confidence ordering and are left out.

C1 — calibration before and after recalibration, binary roles only (A2, A3a, A4, A5): ECE
and Brier of P(positive) as logged, then after Platt scaling (logistic regression on the
logit) and isotonic regression, each fitted out of fold (5-fold, grouped by the role's unit:
query, answer or example) so no item is scored by a map fitted on itself.

Run: uv run python -m jevbench.analysis.confidence_checks
"""

import json
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from jevbench.analysis.blockB import _v1, load_rows, with_retry
from jevbench.metrics.calibration import calibration
from jevbench.roles.blockB.compare import unit_of
from jevbench.roles.blockB.metrics import correctness
from jevbench.settings import Settings, get_settings

C2_ROLES = ("a2_filter", "a3a", "a3b", "a4_abstention", "a5_groundedness")
C1_ROLES = ("a2_filter", "a3a", "a4_abstention", "a5_groundedness")
TOPS = (0.1, 0.2, 0.5)
EPS = 1e-4


def top_confidence(rows: list) -> dict | None:
    usable = [r for r in rows if r.probabilities and correctness(r) is not None]
    if not usable:
        return None
    conf = np.array([max(r.probabilities.values()) for r in usable])
    if np.ptp(conf) == 0:
        return None
    correct = np.array([bool(correctness(r)) for r in usable])
    order = np.argsort(-conf, kind="stable")
    out = {"n": len(usable), "accuracy_all": float(correct.mean())}
    for top in TOPS:
        k = max(1, int(round(top * len(usable))))
        out[f"accuracy_top_{int(top * 100)}"] = float(correct[order[:k]].mean())
        out[f"min_confidence_top_{int(top * 100)}"] = float(conf[order[k - 1]])
    return out


def recalibrated(role: str, rows: list) -> dict | None:
    usable = [r for r in rows if r.meta.get("positive_prob") is not None and isinstance(r.gold_label, bool)]
    if len(usable) < 50:
        return None
    p = np.clip(np.array([float(r.meta["positive_prob"]) for r in usable]), EPS, 1 - EPS)
    y = np.array([bool(r.gold_label) for r in usable])
    if len(set(y)) < 2 or np.ptp(p) == 0:
        return None
    groups = np.array([unit_of(role, r) for r in usable])
    folds = min(5, len(set(groups)))
    platt, iso = np.zeros_like(p), np.zeros_like(p)
    logit = np.log(p / (1 - p)).reshape(-1, 1)
    for train, test in GroupKFold(n_splits=folds).split(p, y, groups):
        if len(set(y[train])) < 2:
            platt[test], iso[test] = p[test], p[test]
            continue
        platt[test] = LogisticRegression().fit(logit[train], y[train]).predict_proba(logit[test])[:, 1]
        isotonic = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)
        iso[test] = isotonic.fit(p[train], y[train]).predict(p[test])
    def scores(values: np.ndarray) -> dict:
        c = calibration(values.tolist(), y.tolist())
        return {"ece": c.ece, "brier": c.brier}
    # A hard 0/1 answer has two values; recalibrating it only maps them to class frequencies,
    # which drives ECE to ~0 without making the model more useful. Flagged in the report.
    return {"n": len(usable), "positive_rate": float(y.mean()), "binary_output": len(np.unique(p)) <= 2,
            "logged": scores(p),
            "platt": scores(platt), "isotonic": scores(iso)}


def run(settings: Settings | None = None) -> dict:
    rows = _v1(with_retry(load_rows(settings)))
    out: dict = {"c2": {}, "c1": {}}
    for role in sorted(set(C2_ROLES) | set(C1_ROLES)):
        role_rows = [r for r in rows if r.role == role]
        for model in sorted({r.model_requested for r in role_rows}):
            group = [r for r in role_rows if r.model_requested == model]
            if role in C2_ROLES and (value := top_confidence(group)):
                out["c2"].setdefault(role, {})[model] = value
            if role in C1_ROLES and (value := recalibrated(role, group)):
                out["c1"].setdefault(role, {})[model] = value
    return out


def _markdown(data: dict) -> str:
    lines = ["# Confidence checks on Block B (checklist C2 and C1)", "",
             "Block B V1 decisions with the schema retry substituted. Models with argmax-only output are "
             "absent (no confidence ordering).", "",
             "## C2 — accuracy among the most confident decisions", "",
             "| role | model | n | all | top 50% | top 20% | top 10% | confidence at top 10% |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for role, models in data["c2"].items():
        for model, v in models.items():
            lines.append(f"| {role} | {model} | {v['n']} | {v['accuracy_all']:.3f} | {v['accuracy_top_50']:.3f} | "
                         f"{v['accuracy_top_20']:.3f} | {v['accuracy_top_10']:.3f} | "
                         f"{v['min_confidence_top_10']:.3f} |")
    lines += ["", "## C1 — recalibration (out-of-fold, 5 folds grouped by unit)", "",
              "† hard 0/1 answers (argmax only): recalibration only maps the two values to class "
              "frequencies, so the recalibrated ECE is not comparable to a graded probability.", "",
              "| role | model | n | pos rate | ECE logged | ECE Platt | ECE isotonic | Brier logged | Brier Platt "
              "| Brier isotonic |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for role, models in data["c1"].items():
        for model, v in models.items():
            mark = " †" if v["binary_output"] else ""
            lines.append(f"| {role} | {model}{mark} | {v['n']} | {v['positive_rate']:.2f} | "
                         f"{v['logged']['ece']:.3f} | "
                         f"{v['platt']['ece']:.3f} | {v['isotonic']['ece']:.3f} | {v['logged']['brier']:.3f} | "
                         f"{v['platt']['brier']:.3f} | {v['isotonic']['brier']:.3f} |")
    return "\n".join(lines) + "\n"


def main(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    out = settings.results_dir / "faz2"
    out.mkdir(parents=True, exist_ok=True)
    data = run(settings)
    (out / "confidence_checks.json").write_text(json.dumps(data, indent=2) + "\n")
    path = out / "confidence_checks.md"
    path.write_text(_markdown(data))
    return path


if __name__ == "__main__":
    print(main())

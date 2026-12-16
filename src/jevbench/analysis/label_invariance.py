"""Report for the option-name invariance test (checklist T3), from `runs/b_t3_labels-test-*`.

Per role, model and variant: accuracy against gold (positive when the positive option wins),
AUROC of P(positive option), the share of items whose yes/no decision differs from the same
model's noul answer in the Block B V1 log, the same against the `semantic` variant, and the
mean |ΔP(positive)| against noul. A model that follows the option descriptions shows small
flip rates everywhere; one that follows the option names flips on `swapped`.

Run: uv run python -m jevbench.analysis.label_invariance
"""

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockB.label_invariance import MODELS, ROLES, VARIANTS
from jevbench.settings import Settings, get_settings


def _read(settings: Settings, pattern: str) -> list:
    rows = []
    for path in sorted(settings.runs_dir.glob(f"{pattern}/calls.jsonl")):
        rows.extend(r for r in JsonlLogger(path.parent.name, settings).read() if not r.warmup)
    return rows


def _p_positive(row) -> float | None:
    if not row.valid_output or not row.probabilities:
        return None
    return float(row.probabilities.get(row.request_params["positive_option"], 0.0))


def summarise(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    t3 = _read(settings, "b_t3_labels-test-*")
    out: dict = {}
    for role in ROLES:
        noul = {(r.model_requested, r.example_id): r for r in _read(settings, f"b_{role}-test-*")
                if r.variant == "V1" and r.model_requested in MODELS}
        for model in MODELS:
            ref = {eid: (r.meta.get("positive_prob") if r.valid_output else None)
                   for (m, eid), r in noul.items() if m == model}
            by_variant = {}
            for variant in VARIANTS:
                rows = [r for r in t3 if r.role == role and r.model_requested == model
                        and r.variant == f"T3-{variant}"]
                by_variant[variant] = {r.example_id: (_p_positive(r), r.gold_label) for r in rows}
            semantic = by_variant["semantic"]
            noul_rows = {eid: (p, None) for eid, p in ref.items()}
            gold = {eid: g for v in by_variant.values() for eid, (_, g) in v.items()}
            for variant, table in [("noul (V1 log)", noul_rows), *by_variant.items()]:
                ids = [eid for eid, (p, _) in table.items() if p is not None and gold.get(eid) is not None]
                if not ids:
                    continue
                p = np.array([table[i][0] for i in ids])
                y = np.array([bool(gold[i]) for i in ids])
                decision = p >= 0.5

                def flips(other: dict, ids=ids, decision=decision) -> tuple[float | None, int]:
                    shared = [k for k, i in enumerate(ids) if other.get(i, (None,))[0] is not None]
                    if not shared:
                        return None, 0
                    theirs = np.array([other[ids[k]][0] >= 0.5 for k in shared])
                    return float(np.mean(decision[shared] != theirs)), len(shared)

                flip_noul, n_noul = flips(noul_rows)
                flip_sem, _ = flips(semantic)
                shared = [k for k, i in enumerate(ids) if ref.get(i) is not None]
                out.setdefault(role, {}).setdefault(model, {})[variant] = {
                    "n": len(ids),
                    "invalid": sum(1 for v in table.values() if v[0] is None),
                    "accuracy": float(np.mean(decision == y)),
                    "auroc": float(roc_auc_score(y, p)) if len(set(y)) == 2 else None,
                    "flip_vs_noul": flip_noul, "flip_vs_noul_n": n_noul,
                    "flip_vs_semantic": flip_sem,
                    "mean_abs_dp_vs_noul": float(np.mean([abs(p[k] - ref[ids[k]]) for k in shared]))
                    if shared else None,
                }
    return out


def _fmt(value, pct: bool = False) -> str:
    if value is None:
        return "—"
    return f"{value:.1%}" if pct else f"{value:.3f}"


def _markdown(data: dict) -> str:
    lines = [
        "# Option-name invariance (Tang & Zheng checklist T3)", "",
        "Same items as Block B (A2: 20 queries × 10 passages; A4: 150). Each noul question re-asked as a "
        "two-option Choice whose descriptions are the noul criteria: `semantic` names match the "
        "descriptions, `neutral` = A/B, `swapped` = the semantic names on the opposite descriptions, "
        "`reversed` = semantic names with the negative option first. Decision = P(option carrying the "
        "`true` description) ≥ 0.5. Flip = the yes/no decision differs from the reference.", "",
    ]
    for role, models in data.items():
        for model, variants in models.items():
            lines += [f"## {role} — {model}", "",
                      "| variant | n | invalid | accuracy | AUROC | flip vs noul | flip vs semantic "
                      "| mean abs ΔP vs noul |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|"]
            for variant, v in variants.items():
                lines.append(f"| {variant} | {v['n']} | {v['invalid']} | {_fmt(v['accuracy'])} | "
                             f"{_fmt(v['auroc'])} | "
                             f"{_fmt(v['flip_vs_noul'], True)} | {_fmt(v['flip_vs_semantic'], True)} | "
                             f"{_fmt(v['mean_abs_dp_vs_noul'])} |")
            lines.append("")
    return "\n".join(lines) + "\n"


def main(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    out = settings.results_dir / "faz2"
    out.mkdir(parents=True, exist_ok=True)
    data = summarise(settings)
    (out / "label_invariance.json").write_text(json.dumps(data, indent=2) + "\n")
    path = out / "label_invariance.md"
    path.write_text(_markdown(data))
    return path


if __name__ == "__main__":
    print(main())

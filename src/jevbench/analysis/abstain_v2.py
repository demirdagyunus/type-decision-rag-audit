"""Roadmap 1.3 report: the new abstain thresholds on test, plus AURC and coverage–risk curves.

Threshold-free part: on each test set and generator, every question gets the P5 confidence
(Jev's P(sufficient) on the P5 context) and the loss of the answer the generator gives on
that same context (the P4 answer, since P4 and P5 share the context). Three losses:

  generator  1 − EM on answerable; on gold-removed, 0 if the generator itself answers
             "unknown", else 1. The value of abstaining beyond the generator's own refusal.
  handoff    1 − EM on answerable; 1 on every gold-removed question that is not handed off.
             The generator's "unknown" does not count: only the hand-off resolves it.
  answerable 1 − EM, answerable questions only: does confidence track correctness.

Sorting by confidence gives the coverage–risk curve; AURC is its mean, E-AURC subtracts
the oracle ordering. The passage count of the context is scored the
same way as a surface baseline (the leakage check showed it separates the two classes).

Threshold part: P5 and P6 rerun with the dev-chosen thresholds (`c_a13_*`, `cx_<ds>_a13_*`)
next to the earlier P5/P6 rows.

Run: uv run python -m jevbench.analysis.abstain_v2
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from jevbench.analysis.blockC import load_traces
from jevbench.engine.budget import block_c_config
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a3_routing.closed_book import _normalise
from jevbench.roles.blockC.metrics import summarise
from jevbench.settings import Settings, get_settings

TEST_SETS = {"original": "c_", "hotpotqa": "cx_hotpotqa_", "2wiki": "cx_2wiki_"}
SETTING = {"original": "original", "hotpotqa": "hotpotqa", "2wiki": "2wiki"}
BOOT = 1000


def _run_rows(settings: Settings, prefix: str, pipeline: str, size: str) -> list:
    paths = sorted(settings.runs_dir.glob(f"{prefix}{pipeline}-{size}-*/calls.jsonl"))
    if not paths:
        return []
    return JsonlLogger(paths[-1].parent.name, settings).read()


def confidences(settings: Settings, prefix: str) -> dict[str, dict]:
    """P(sufficient) and context size per question, from the P5 abstain rows."""
    out: dict[str, dict] = {}
    for size in ("small", "large"):
        for row in _run_rows(settings, prefix, "P5", size):
            if row.role != "abstain" or row.example_id in out:
                continue
            prob = row.meta.get("positive_prob") if row.valid_output else None
            out[row.example_id] = {"p": prob, "n": row.meta.get("n_passages")}
    return out


LOSSES = ("generator", "handoff", "answerable")


def losses(settings: Settings, prefix: str, size: str, kind: str = "generator") -> dict[str, dict]:
    out = {}
    for row in _run_rows(settings, prefix, "P4", size):
        if row.role != "trace":
            continue
        answerable = bool(row.meta["answerable"])
        if kind == "answerable" and not answerable:
            continue
        said_unknown = _normalise(str(row.meta.get("answer", ""))) == "unknown"
        if answerable:
            loss = 1.0 - float(row.meta["em"])
        else:
            loss = 0.0 if (kind == "generator" and said_unknown) else 1.0
        out[row.example_id] = {"loss": loss, "answerable": answerable}
    return out


def curve(conf: np.ndarray, loss: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Coverage and selective risk after answering the k most confident, k = 1..n.

    Ties in confidence are broken by the mean loss of the tie group (expected risk), so a
    coarse confidence such as a passage count is not flattered or punished by sort order.
    """
    order = np.argsort(-conf, kind="stable")
    conf, loss = conf[order], loss[order]
    smoothed = loss.astype(float).copy()
    start = 0
    while start < len(conf):
        end = start
        while end + 1 < len(conf) and conf[end + 1] == conf[start]:
            end += 1
        smoothed[start:end + 1] = loss[start:end + 1].mean()
        start = end + 1
    cumulative = np.cumsum(smoothed)
    k = np.arange(1, len(loss) + 1)
    return k / len(loss), cumulative / k


def aurc(conf: np.ndarray, loss: np.ndarray) -> float:
    return float(curve(conf, loss)[1].mean())


def oracle_aurc(loss: np.ndarray) -> float:
    return aurc(-loss.astype(float), loss)


def _boot(conf: np.ndarray, loss: np.ndarray, groups: np.ndarray, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    unique = np.unique(groups)
    index = {g: np.flatnonzero(groups == g) for g in unique}
    values = []
    for _ in range(BOOT):
        picked = np.concatenate([index[g] for g in rng.choice(unique, len(unique))])
        values.append(aurc(conf[picked], loss[picked]) - oracle_aurc(loss[picked]))
    low, high = np.percentile(values, [2.5, 97.5])
    return float(low), float(high)


def threshold_free(settings: Settings) -> dict:
    out: dict = {}
    for name, prefix in TEST_SETS.items():
        conf_by_id = confidences(settings, prefix)
        for size, kind in ((size, kind) for size in ("small", "large") for kind in LOSSES):
            loss_by_id = losses(settings, prefix, size, kind)
            ids = sorted(set(conf_by_id) & set(loss_by_id))
            if not ids:
                continue
            # An invalid probability answers (fails open): treat it as the most confident.
            p = np.array([conf_by_id[i]["p"] if conf_by_id[i]["p"] is not None else np.inf for i in ids])
            n = np.array([float(conf_by_id[i]["n"] or 0) for i in ids])
            loss = np.array([loss_by_id[i]["loss"] for i in ids])
            groups = np.array([i.split("#")[0] for i in ids])
            oracle = oracle_aurc(loss)
            jev = aurc(p, loss)
            count = aurc(n, loss)
            cov, risk = curve(p, loss)
            cov_n, risk_n = curve(n, loss)
            out[f"{name}/{size}/{kind}"] = {
                "questions": len(ids),
                "answerable": int(sum(loss_by_id[i]["answerable"] for i in ids)),
                "invalid_confidence": int(np.isinf(p).sum()),
                "full_coverage_risk": float(loss.mean()),
                "aurc_jev": jev, "aurc_passage_count": count, "aurc_oracle": oracle,
                "e_aurc_jev": jev - oracle, "e_aurc_jev_ci95": _boot(p, loss, groups),
                "e_aurc_passage_count": count - oracle,
                "e_aurc_passage_count_ci95": _boot(n, loss, groups),
                "e_aurc_random": float(loss.mean()) - oracle,
                "curve_jev": {"coverage": cov[::5].round(4).tolist(), "risk": risk[::5].round(4).tolist()},
                "curve_passage_count": {"coverage": cov_n[::5].round(4).tolist(),
                                        "risk": risk_n[::5].round(4).tolist()},
            }
    return out


def _summary_rows(settings: Settings, prefix: str, cfg: dict) -> dict[tuple[str, str], dict]:
    rows = summarise(
        load_traces(settings, prefix), retrieval_per_query=float(cfg["cost_model"]["retrieval_per_query_usd"]),
        human_usd=2.0, jev_price_per_m=float(cfg["jev"]["price_in_per_m"]),
    )
    return {(r.pipeline, r.generator): {
        "em": r.em, "f1": r.f1, "false_abstention": r.false_abstention, "true_abstention": r.true_abstention,
        "api_per_1k": r.api_cost / r.queries * 1000 if r.queries else 0.0,
        "with_handoff_per_1k": r.cost_per_1k, "queries": r.queries, "handoffs": r.handoffs,
    } for r in rows if r.pipeline in ("P4", "P5", "P6")}


def threshold_rerun(settings: Settings) -> dict:
    dev = json.loads((settings.results_dir / "faz1" / "abstain_v2_dev.json").read_text())
    cfg = block_c_config()
    out: dict = {}
    for name, prefix in TEST_SETS.items():
        old = _summary_rows(settings, prefix, cfg)
        new = _summary_rows(settings, f"{prefix}a13_", cfg)
        chosen = dev["settings"][SETTING[name]]
        out[name] = {
            "old_threshold": chosen["old_threshold"], "new_threshold": chosen["chosen"]["threshold"],
            "rows": [
                {"pipeline": pipe, "generator": gen, "which": which, **values}
                for (pipe, gen), values in sorted(old.items()) for which in ("old",)
            ] + [
                {"pipeline": pipe, "generator": gen, "which": "new", **values}
                for (pipe, gen), values in sorted(new.items())
            ],
        }
    return out


def _plot(free: dict, out: Path) -> None:
    for key, value in free.items():
        if not key.endswith("/generator") and not key.endswith("/handoff"):
            continue
        figure, axes = plt.subplots(figsize=(5, 4))
        axes.plot(value["curve_jev"]["coverage"], value["curve_jev"]["risk"], label="Jev P(sufficient)")
        axes.plot(value["curve_passage_count"]["coverage"], value["curve_passage_count"]["risk"],
                  label="passage count", linestyle="--")
        axes.axhline(value["full_coverage_risk"], color="grey", linewidth=0.8, label="random")
        axes.set_xlabel("coverage")
        axes.set_ylabel("selective risk")
        axes.set_title(key)
        axes.legend()
        figure.tight_layout()
        figure.savefig(out / f"coverage_risk_{key.replace('/', '_')}.png", dpi=120)
        plt.close(figure)


def _markdown(free: dict, rerun: dict) -> str:
    lines = [
        "# Abstention v2 — new thresholds, AURC and coverage–risk (roadmap 1.3)", "",
        "Loss: 1 − EM on answerable questions; on gold-removed questions 0 when the generator answers "
        "`unknown`, else 1 (`generator` loss). `handoff` loss counts every gold-removed question that is "
        "not handed off as an error; `answerable` uses answerable questions only. Confidence: Jev "
        "P(sufficient) on the P5 context; answers: P4 on the same context. "
        "E-AURC = AURC − oracle AURC (lower is better); random = full-coverage risk − oracle. "
        "95% CIs resample base questions (an answerable item and its gold-removed copy move together).", "",
        "## Threshold-free", "",
        "| test set / generator / loss | n | risk @100% | AURC Jev | E-AURC Jev [95% CI] "
        "| E-AURC passage count [95% CI] | E-AURC random |",
        "|---|---:|---:|---:|---|---|---:|",
    ]
    for key, v in free.items():
        lo, hi = v["e_aurc_jev_ci95"]
        clo, chi = v["e_aurc_passage_count_ci95"]
        lines.append(
            f"| {key} | {v['questions']} | {v['full_coverage_risk']:.3f} | {v['aurc_jev']:.3f} | "
            f"{v['e_aurc_jev']:.3f} [{lo:.3f}, {hi:.3f}] | "
            f"{v['e_aurc_passage_count']:.3f} [{clo:.3f}, {chi:.3f}] | "
            f"{v['e_aurc_random']:.3f} |"
        )
    lines += ["", "## Rerun with the dev-chosen thresholds", ""]
    for name, block in rerun.items():
        lines += [
            f"### {name}: abstain below {block['old_threshold']:g} (old) → {block['new_threshold']:g} (new)", "",
            "| pipeline | generator | threshold | EM | F1 | false abs | true abs | API $/1k | with handoff $/1k |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for r in block["rows"]:
            if r["pipeline"] == "P4" and r["which"] == "new":
                continue
            lines.append(
                f"| {r['pipeline']} | {r['generator']} | {r['which']} | {r['em']:.3f} | {r['f1']:.3f} | "
                f"{r['false_abstention']:.1%} | {r['true_abstention']:.1%} | {r['api_per_1k']:.3f} | "
                f"{r['with_handoff_per_1k']:.2f} |"
            )
        lines.append("")
    return "\n".join(lines) + "\n"


def main(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    out = settings.results_dir / "faz1"
    out.mkdir(parents=True, exist_ok=True)
    free = threshold_free(settings)
    rerun = threshold_rerun(settings)
    (out / "abstain_v2.json").write_text(json.dumps({"threshold_free": free, "rerun": rerun}, indent=2) + "\n")
    _plot(free, out)
    path = out / "abstain_v2.md"
    path.write_text(_markdown(free, rerun))
    return path


if __name__ == "__main__":
    print(main())

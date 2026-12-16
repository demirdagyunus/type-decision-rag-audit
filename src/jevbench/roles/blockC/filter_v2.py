"""Filter threshold chosen by a pre-registered rule that protects gold passages.

The evidence experiment shows that the EM lost by P4 is gold lost by the filter. A
production filter treats dropping a needed passage as the expensive error, so the
threshold is chosen on dev data by a rule written down first, as for the abstain
threshold (roadmap 1.3):

1. `write_prereg` writes `results/faz1/filter_preregistration.json` before any dev
   score is looked at, and refuses to overwrite it.
2. `select_dev` reads the Jev filter scores already logged by `c abstain-dev`
   (`runs/cx_abstaindev-<setting>-dev-*`: 200 answerable + 75 gold-removed questions per
   setting, built exactly as P5 builds its context) and applies the rule. No API calls.
3. `offline_test` reports, from the P4 test logs, how much gold the old and the chosen
   threshold keep. No API calls. The EM effect needs `c run --filter-v2`.

Rule: the highest threshold on the grid at which at least `min_all_gold_kept` of the
answerable dev questions keep every gold passage that reached the filter. A passage is
kept when its answer is valid and P(true) ≥ threshold, as in `stages.filter_passages`.

"Keep the passage when Jev is unsure" is the same thing as a lower threshold for a
single-threshold filter; what this module adds is that the threshold is fixed in advance
and chosen for gold retention, not read off the test set.

The abstain threshold of P5 was chosen on contexts filtered at the old threshold; with a
new filter threshold the sufficiency scores see more passages. Report this with any
`a13f14` result.
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.settings import Settings, get_settings

SETTINGS = ("original", "hotpotqa", "2wiki")
DEV_PREFIX = "cx_abstaindev-"


def prereg_path(settings: Settings) -> Path:
    return settings.results_dir / "faz1" / "filter_preregistration.json"


def result_path(settings: Settings) -> Path:
    return settings.results_dir / "faz1" / "filter_v2_dev.json"


def offline_path(settings: Settings) -> Path:
    return settings.results_dir / "faz1" / "filter_v2_test.json"


def default_rule(min_all_gold: float = 0.95) -> dict:
    return {
        "version": 1,
        "objective": ("highest filter threshold at which at least min_all_gold_kept of the answerable "
                      "dev questions keep every gold passage that reached the filter"),
        "min_all_gold_kept": float(min_all_gold),
        "grid": {"start": 0.05, "stop": 0.95, "step": 0.05},
        "ties": "not possible: gold retention does not rise with the threshold",
        "if_none_qualifies": "lowest grid threshold, flagged infeasible",
        "kept_when": "valid answer and P(true) >= threshold (stages.filter_passages)",
        "dev_scores": "Jev filter rows of runs/cx_abstaindev-<setting>-dev-* (logged by `c abstain-dev`)",
        "settings": list(SETTINGS),
    }


def write_prereg(settings: Settings | None = None, min_all_gold: float = 0.95) -> Path:
    """Write the rule once. The file's bytes are hashed by `select_dev`, so it is never rewritten."""
    settings = settings or get_settings()
    if not 0.0 < min_all_gold <= 1.0:
        raise ValueError("min_all_gold must be in (0, 1]")
    path = prereg_path(settings)
    if path.exists():
        raise FileExistsError(f"{path} exists; a pre-registered rule is not rewritten")
    rule = default_rule(min_all_gold)
    rule["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rule, indent=2) + "\n")
    return path


def load_rule(settings: Settings) -> tuple[dict, str]:
    path = prereg_path(settings)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run `jevbench c filter-prereg` before `c filter-dev`")
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:16]


def thresholds(rule: dict) -> list[float]:
    grid = rule["grid"]
    count = int(round((grid["stop"] - grid["start"]) / grid["step"]))
    return [round(grid["start"] + i * grid["step"], 4) for i in range(count + 1)]


@dataclass
class QuestionScores:
    """One question's filter inputs: (P(true) or None if invalid, is gold, input tokens) per passage."""

    question_id: str
    answerable: bool
    passages: list[tuple[float | None, bool, int]] = field(default_factory=list)
    gold_in_pool: int = 0


def _is_gold(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1")
    return bool(value)


def question_scores(rows: list[CallLog]) -> list[QuestionScores]:
    """Group a run's filter rows by question.

    Answerability comes from abstain rows (gold label) or trace rows (`meta.answerable`);
    the gold count of the whole pool comes from rerank rows, so gold lost before the filter
    (top-k below the pool size) is counted too.
    """
    answerable: dict[str, bool] = {}
    pool_gold: dict[str, set[str]] = {}
    seen: dict[str, dict[str, tuple[float | None, bool, int]]] = {}
    for row in rows:
        question = str(row.meta.get("question_id") or row.example_id)
        if row.role == "abstain":
            answerable[row.example_id] = _is_gold(row.gold_label)
        elif row.role == "trace" and "answerable" in row.meta:
            answerable[row.example_id] = bool(row.meta["answerable"])
        elif row.role == "rerank" and row.prob_method != "local":
            # A set of doc ids: a rerank rule that also asks a bridge question logs a passage twice.
            if _is_gold(row.gold_label):
                pool_gold.setdefault(question, set()).add(str(row.meta.get("doc_id", row.example_id)))
            else:
                pool_gold.setdefault(question, set())
        elif row.role == "filter":
            prob = row.meta.get("positive_prob")
            if prob is None and row.probabilities:
                prob = row.probabilities.get("true")
            prob = float(prob) if (row.valid_output and prob is not None) else None
            doc = str(row.meta.get("doc_id", row.example_id))
            seen.setdefault(question, {})[doc] = (prob, _is_gold(row.gold_label), int(row.input_tokens))
    out = []
    for question, docs in seen.items():
        if question not in answerable:
            raise ValueError(f"no abstain or trace row says whether {question} is answerable")
        passages = list(docs.values())
        gold_reached = sum(1 for _, gold, _ in passages if gold)
        gold_pool = len(pool_gold[question]) if question in pool_gold else gold_reached
        out.append(QuestionScores(question, answerable[question], passages, max(gold_pool, gold_reached)))
    return sorted(out, key=lambda q: q.question_id)


def _kept(prob: float | None, threshold: float) -> bool:
    return prob is not None and prob >= threshold


def retention(questions: list[QuestionScores], threshold: float) -> dict:
    """Gold and passage retention of the answerable questions at one threshold."""
    scored = [q for q in questions if q.answerable and any(gold for _, gold, _ in q.passages)]
    all_kept = 0
    all_kept_pool = 0
    gold_total = gold_kept = 0
    passages_total = passages_kept = 0
    tokens_total = tokens_kept = 0
    for q in (q for q in questions if q.answerable):
        for prob, gold, tokens in q.passages:
            keep = _kept(prob, threshold)
            passages_total += 1
            passages_kept += keep
            tokens_total += tokens
            tokens_kept += tokens if keep else 0
            if gold:
                gold_total += 1
                gold_kept += keep
    for q in scored:
        if all(_kept(prob, threshold) for prob, gold, _ in q.passages if gold):
            all_kept += 1
    # Of pool: every answerable question with gold in its pool, including those whose gold
    # the rerank cut dropped before the filter (as the pipeline's own all-gold rate counts them).
    pooled = [q for q in questions if q.answerable and q.gold_in_pool > 0]
    for q in pooled:
        reached = [_kept(prob, threshold) for prob, gold, _ in q.passages if gold]
        if reached and all(reached) and len(reached) >= q.gold_in_pool:
            all_kept_pool += 1
    n = len(scored)
    return {
        "threshold": threshold,
        "questions": n,
        "questions_with_gold_in_pool": len(pooled),
        "all_gold_kept": all_kept / n if n else 0.0,
        "all_gold_kept_of_pool": all_kept_pool / len(pooled) if pooled else 0.0,
        "gold_recall": gold_kept / gold_total if gold_total else 0.0,
        "passages_kept": passages_kept / passages_total if passages_total else 0.0,
        "tokens_kept": tokens_kept / tokens_total if tokens_total else 0.0,
    }


def sweep(questions: list[QuestionScores], rule: dict) -> list[dict]:
    return [retention(questions, t) for t in thresholds(rule)]


def choose(points: list[dict], rule: dict) -> dict:
    """Highest threshold that keeps all gold for at least the required share of questions."""
    floor = float(rule["min_all_gold_kept"])
    ok = [p for p in points if p["all_gold_kept"] >= floor]
    if ok:
        return {**max(ok, key=lambda p: p["threshold"]), "feasible": True}
    return {**min(points, key=lambda p: p["threshold"]), "feasible": False}


def _newest(settings: Settings, pattern: str) -> Path:
    found = sorted(settings.runs_dir.glob(f"{pattern}/calls.jsonl"))
    if not found:
        raise FileNotFoundError(f"no run matches runs/{pattern}")
    return found[-1]


def _read(path: Path, settings: Settings) -> list[CallLog]:
    return JsonlLogger(path.parent.name, settings).read()


def _old_threshold(setting: str, settings: Settings) -> float:
    from jevbench.roles.blockC.abstain_v2 import setting_config

    return float(setting_config(setting, settings)["thresholds"]["filter"])


def select_dev(settings: Settings | None = None, old_thresholds: dict[str, float] | None = None) -> Path:
    """Apply the pre-registered rule to the logged dev filter scores of every setting."""
    settings = settings or get_settings()
    rule, digest = load_rule(settings)
    payload: dict = {"rule": rule, "rule_sha256_16": digest, "settings": {}}
    for setting in rule["settings"]:
        path = _newest(settings, f"{DEV_PREFIX}{setting}-dev-*")
        questions = question_scores(_read(path, settings))
        points = sweep(questions, rule)
        old = (old_thresholds or {}).get(setting)
        old = _old_threshold(setting, settings) if old is None else float(old)
        payload["settings"][setting] = {
            "run_id": path.parent.name,
            "dev_answerable": sum(1 for q in questions if q.answerable),
            "dev_removed": sum(1 for q in questions if not q.answerable),
            "invalid": sum(1 for q in questions for prob, _, _ in q.passages if prob is None),
            "old_threshold": old,
            "old_point": retention(questions, old),
            "chosen": choose(points, rule),
            "sweep": points,
        }
    out = result_path(settings)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n")
    out.with_suffix(".md").write_text(_dev_markdown(payload))
    return out


def chosen_threshold(setting: str, settings: Settings | None = None) -> float:
    settings = settings or get_settings()
    path = result_path(settings)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run `jevbench c filter-dev` first")
    payload = json.loads(path.read_text())
    return float(payload["settings"][setting]["chosen"]["threshold"])


def _test_run(settings: Settings, setting: str) -> Path:
    """The newest untagged P4 run of a setting (G-large if there is one): its filter rows are the test scores."""
    from jevbench.analysis.blockC import _split_run_id

    prefix = "c_" if setting == "original" else f"cx_{setting}_"
    newest: dict[str, Path] = {}
    for path in sorted(settings.runs_dir.glob(f"{prefix}P4-*/calls.jsonl")):
        parsed = _split_run_id(path.parent.name, prefix)
        if parsed is not None and parsed[0] == "P4":
            newest[parsed[1]] = path
    if not newest:
        raise FileNotFoundError(f"no untagged P4 run for {setting} under runs/{prefix}P4-*")
    return newest.get("large") or next(iter(newest.values()))


def offline_test(settings: Settings | None = None, old_thresholds: dict[str, float] | None = None) -> Path:
    """Gold kept on each test set at the old and the chosen threshold, from the logged P4 filter scores."""
    settings = settings or get_settings()
    dev = json.loads(result_path(settings).read_text()) if result_path(settings).exists() else None
    if dev is None:
        raise FileNotFoundError(f"{result_path(settings)} is missing: run `jevbench c filter-dev` first")
    payload: dict = {"rule_sha256_16": dev["rule_sha256_16"], "settings": {}}
    for setting, chosen in dev["settings"].items():
        path = _test_run(settings, setting)
        questions = question_scores(_read(path, settings))
        old = (old_thresholds or {}).get(setting, chosen["old_threshold"])
        new = float(chosen["chosen"]["threshold"])
        payload["settings"][setting] = {
            "run_id": path.parent.name,
            "test_answerable": sum(1 for q in questions if q.answerable),
            "old": retention(questions, float(old)),
            "new": retention(questions, new),
        }
    out = offline_path(settings)
    out.write_text(json.dumps(payload, indent=2) + "\n")
    out.with_suffix(".md").write_text(_test_markdown(payload))
    return out


def _dev_markdown(payload: dict) -> str:
    rule = payload["rule"]
    lines = [
        "# Filter threshold on the dev sets (pre-registered)",
        "",
        f"Rule (sha256 {payload['rule_sha256_16']}): {rule['objective']}; "
        f"min_all_gold_kept = {rule['min_all_gold_kept']:.0%}, grid {rule['grid']['start']}–"
        f"{rule['grid']['stop']} step {rule['grid']['step']}. Scores: {rule['dev_scores']}.",
        "",
        "All-gold kept counts gold that reached the filter; `of pool` also counts gold lost by the "
        "rerank cut. Passages and tokens kept are over the answerable questions' filter inputs.",
        "",
        "| setting | dev (ans / removed) | old threshold | old all-gold kept | old passages kept | "
        "new threshold | new all-gold kept (of pool) | new passages kept | feasible |",
        "|---|---|---:|---:|---:|---:|---|---:|---|",
    ]
    for name, s in payload["settings"].items():
        old, new = s["old_point"], s["chosen"]
        lines.append(
            f"| {name} | {s['dev_answerable']} / {s['dev_removed']} | {s['old_threshold']:g} | "
            f"{old['all_gold_kept']:.1%} | {old['passages_kept']:.1%} | {new['threshold']:g} | "
            f"{new['all_gold_kept']:.1%} ({new['all_gold_kept_of_pool']:.1%}) | {new['passages_kept']:.1%} | "
            f"{'yes' if new['feasible'] else 'NO'} |"
        )
    return "\n".join(lines) + "\n"


def _test_markdown(payload: dict) -> str:
    lines = [
        "# Filter threshold on the test sets: gold kept (offline, from P4 logs)",
        "",
        f"Thresholds from `filter_v2_dev.json` (rule sha256 {payload['rule_sha256_16']}). "
        "Same Jev scores as the P4 runs; only the threshold changes. EM needs `c run --filter-v2`.",
        "",
        "| setting | test answerable | old thr | old all-gold kept | old passages kept | "
        "new thr | new all-gold kept | new passages kept | new tokens kept |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, s in payload["settings"].items():
        old, new = s["old"], s["new"]
        lines.append(
            f"| {name} | {s['test_answerable']} | {old['threshold']:g} | {old['all_gold_kept']:.1%} | "
            f"{old['passages_kept']:.1%} | {new['threshold']:g} | {new['all_gold_kept']:.1%} | "
            f"{new['passages_kept']:.1%} | {new['tokens_kept']:.1%} |"
        )
    return "\n".join(lines) + "\n"

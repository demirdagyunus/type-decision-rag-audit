"""A5 task-specific groundedness baselines (roadmap 1.4): LettuceDetect and Vectara HHEM.

Both detectors run locally on exactly the Block B A5 items (the 50 frozen RAGTruth test
answers and their sentence claims) and are scored with the Block B A5 definitions:

- positive class = unsupported / hallucinated;
- a claim is one pysbd sentence of the answer, gold-unsupported when it overlaps a RAGTruth
  hallucination span (`jevbench.data.claims`);
- an answer is predicted hallucinated when any of its claims is predicted unsupported, and is
  gold-hallucinated when any gold claim is unsupported (the RAGTruth response label);
- the 95% CI resamples whole answers (1000 draws, seed 42), as `blockB.compare` does;
- Jev and the LLMs are re-scored from the same V1 logs, invalid outputs counted as wrong.

Detector rows:

- `lettucedetect/span` (headline): the full answer is scored once against the RAGTruth source
  prompt, the input format LettuceDetect was trained on; a claim is unsupported when a predicted
  hallucinated span overlaps the claim's sentence (the same overlap rule that makes the gold).
- `lettucedetect/span-ctx`: the same, but the context is the string Jev and the LLMs saw.
- `lettucedetect/per-claim`: each claim is scored alone as the "answer"; unsupported when any
  span is predicted. Out of distribution for the model (it never saw one-sentence answers with
  their neighbours removed), so it is reported but not the headline.
- `hhem/claim`: HHEM-2.1-open consistency of (context, claim); unsupported when < 0.5, the
  model card's threshold fixed in advance.
- `hhem/answer`: HHEM on (context, full answer); answer-level only.

Run: `uv sync --inexact --extra a5` then `uv run python -m jevbench.analysis.a5_baselines`.
Writes results/faz1/a5_baselines.json and results/faz1/a5_baselines.md.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from jevbench.data.claims import split_sentences
from jevbench.metrics.classification import binary_scores
from jevbench.settings import Settings, get_settings

ROLE = "a5_groundedness"
THRESHOLD = 0.5
N_BOOTSTRAP = 1000
SEED = 42
LETTUCE_MODEL = "KRLabsOrg/lettucedect-base-modernbert-en-v1"
LETTUCE_MAX_LENGTH = 4096
HHEM_MODEL = "vectara/hallucination_evaluation_model"
HHEM_TOKENIZER = "google/flan-t5-base"
HEADLINE_LETTUCE = "lettucedetect/span"


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------


@dataclass
class Claim:
    index: int
    text: str
    start: int
    end: int
    supported: bool


@dataclass
class Answer:
    answer_id: str
    task_type: str
    context: str          # the string Jev and the LLMs were given
    prompt: str           # the RAGTruth generation prompt (LettuceDetect's training input)
    response: str
    claims: list[Claim]

    @property
    def hallucinated(self) -> bool:
        return any(not claim.supported for claim in self.claims)


def default_source_dir(settings: Settings) -> Path:
    return settings.data_dir / "ragtruth-src" / "dataset"


def load_answers(source_dir: Path, settings: Settings | None = None) -> list[Answer]:
    """The Block B A5 test items, regrouped by answer, with offsets and the source prompt."""
    from jevbench.data.ragtruth import load_ragtruth
    from jevbench.roles.blockB.subset import load_subset

    settings = settings or get_settings()
    items = asyncio.run(load_subset(ROLE, "test", source_dir=source_dir, settings=settings))
    examples = {ex.example_id: ex for ex in load_ragtruth(source_dir, split="test")}
    source_of = {}
    with (source_dir / "response.jsonl").open() as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                source_of[str(row["id"])] = str(row["source_id"])
    prompts = {}
    with (source_dir / "source_info.jsonl").open() as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                prompts[str(row["source_id"])] = row.get("prompt", "")

    by_answer: dict[str, list] = defaultdict(list)
    for item in items:
        by_answer[item.meta["answer_id"]].append(item)

    answers = []
    for answer_id, group in by_answer.items():
        example = examples[answer_id]
        sentences = split_sentences(example.response)
        if len(sentences) != len(group):
            raise ValueError(f"answer {answer_id}: {len(sentences)} sentences vs {len(group)} items")
        claims = []
        for item, (text, start, end) in zip(sorted(group, key=lambda i: i.meta["claim_index"]), sentences):
            if item.state["claim"] != text:
                raise ValueError(f"claim text mismatch in {item.example_id}")
            claims.append(Claim(int(item.meta["claim_index"]), text, start, end, bool(item.gold)))
        answers.append(Answer(answer_id, str(group[0].meta.get("task_type", "")), group[0].state["context"],
                              prompts[source_of[answer_id]], example.response, claims))
    return answers


# ---------------------------------------------------------------------------
# Span -> claim mapping (pure, unit-tested)
# ---------------------------------------------------------------------------


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    """Half-open character intervals; the same rule `label_claims` uses for the gold."""
    return a_start < b_end and a_end > b_start


def claims_from_spans(claims: list[tuple[int, int]], spans: list[dict]) -> list[tuple[bool, float]]:
    """For each claim (start, end) in answer offsets: (any predicted span overlaps, max span confidence)."""
    out = []
    for start, end in claims:
        hits = [float(span.get("confidence", 1.0)) for span in spans
                if overlaps(start, end, int(span["start"]), int(span["end"]))]
        out.append((bool(hits), max(hits) if hits else 0.0))
    return out


def any_span(spans: list[dict]) -> tuple[bool, float]:
    """Per-claim mode: the claim itself is the answer, so any span flags it."""
    if not spans:
        return False, 0.0
    return True, max(float(span.get("confidence", 1.0)) for span in spans)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


@dataclass
class Unit:
    """One answer: gold and predicted unsupported flags per claim, plus an unsupported score."""
    answer_id: str
    gold: list[bool]                       # claim unsupported
    pred: list[bool] | None                # None for answer-only systems
    score: list[float] | None              # higher = more likely unsupported
    answer_gold: bool
    answer_pred: bool
    answer_score: float | None = None


def _auroc(gold: list[bool], score: list[float]) -> float | None:
    if len(set(gold)) < 2:
        return None
    return float(roc_auc_score(gold, score))


def point_metrics(units: list[Unit]) -> dict:
    out: dict = {"answers": len(units)}
    if units and units[0].pred is not None:
        gold = [g for u in units for g in u.gold]
        pred = [p for u in units for p in u.pred]  # type: ignore[union-attr]
        s = binary_scores(gold, pred)
        out.update(claims=len(gold), claim_f1=s.f1, claim_precision=s.precision, claim_recall=s.recall,
                   claim_accuracy=s.accuracy, claim_positive=s.support_positive)
        if units[0].score is not None:
            out["claim_auroc"] = _auroc(gold, [x for u in units for x in u.score])  # type: ignore[union-attr]
    a_gold = [u.answer_gold for u in units]
    a_pred = [u.answer_pred for u in units]
    s = binary_scores(a_gold, a_pred)
    out.update(answer_f1=s.f1, answer_precision=s.precision, answer_recall=s.recall,
               answer_accuracy=s.accuracy, answer_positive=s.support_positive)
    if units and units[0].answer_score is not None:
        out["answer_auroc"] = _auroc(a_gold, [u.answer_score for u in units])  # type: ignore[misc]
    return out


METRIC_KEYS = ("claim_f1", "claim_precision", "claim_recall", "claim_accuracy", "claim_auroc",
               "answer_f1", "answer_precision", "answer_recall", "answer_accuracy", "answer_auroc")


def bootstrap(systems: dict[str, list[Unit]], n: int = N_BOOTSTRAP, seed: int = SEED,
              reference: str | None = None) -> dict[str, dict]:
    """Cluster bootstrap over answers, the same draws for every system so differences are paired."""
    ids = sorted(u.answer_id for u in next(iter(systems.values())))
    indexed = {name: {u.answer_id: u for u in units} for name, units in systems.items()}
    for name, by_id in indexed.items():
        if sorted(by_id) != ids:
            raise ValueError(f"{name} is not scored on the same answers")
    rng = np.random.default_rng(seed)
    draws: dict[str, dict[str, list[float]]] = {name: defaultdict(list) for name in systems}
    for _ in range(n):
        picked = [ids[i] for i in rng.integers(0, len(ids), len(ids))]
        for name, by_id in indexed.items():
            m = point_metrics([by_id[a] for a in picked])
            for key in METRIC_KEYS:
                if m.get(key) is not None:
                    draws[name][key].append(m[key])
    out = {}
    for name in systems:
        point = point_metrics(systems[name])
        ci = {key: [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]
              for key, v in draws[name].items() if v}
        entry = {"point": point, "ci95": ci}
        if reference and reference in systems and name != reference:
            diff = {}
            for key in ("claim_f1", "answer_f1"):
                a, b = draws[name].get(key), draws[reference].get(key)
                if a and b and len(a) == len(b) and point.get(key) is not None:
                    d = np.array(a) - np.array(b)
                    diff[key] = {"delta": point[key] - point_metrics(systems[reference])[key],
                                 "ci95": [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]}
            entry["minus_" + reference] = diff
        out[name] = entry
    return out


# ---------------------------------------------------------------------------
# Logged systems (Jev and the LLMs)
# ---------------------------------------------------------------------------


def logged_units(settings: Settings, answers: list[Answer]) -> tuple[dict[str, list[Unit]], dict]:
    from jevbench.analysis.blockB import _v1, load_rows
    from jevbench.roles.blockB.compare import penalise_invalid
    from jevbench.roles.blockB.metrics import quality_of

    rows = [row for row in _v1(load_rows(settings)) if row.role == ROLE]
    expected = {f"{a.answer_id}#c{c.index}" for a in answers for c in a.claims}
    gold_of = {f"{a.answer_id}#c{c.index}": not c.supported for a in answers for c in a.claims}
    systems, checks = {}, {}
    for model in sorted({row.model_requested for row in rows}):
        group = penalise_invalid(ROLE, [row for row in rows if row.model_requested == model])
        seen = {row.example_id for row in group}
        by_id = {row.example_id: row for row in group}
        invalid = sum(1 for row in rows if row.model_requested == model
                      and (not row.valid_output or row.meta.get("positive_prob") is None))
        checks[model] = {"rows": len(group), "missing": len(expected - seen), "extra": len(seen - expected),
                         "invalid_counted_wrong": invalid,
                         "gold_disagreements": sum(1 for i in expected & seen
                                                   if (not bool(by_id[i].gold_label)) != gold_of[i]),
                         "blockB_claim_f1": quality_of(ROLE, group)[model].value}
        units = []
        for a in answers:
            ids = [f"{a.answer_id}#c{c.index}" for c in a.claims]
            if not all(i in by_id for i in ids):
                break
            probs = [float(by_id[i].meta["positive_prob"]) for i in ids]
            pred = [p < THRESHOLD for p in probs]
            units.append(Unit(a.answer_id, [not c.supported for c in a.claims], pred, [1 - p for p in probs],
                              a.hallucinated, any(pred), max(1 - p for p in probs)))
        else:
            systems[model] = units
    return systems, checks


# ---------------------------------------------------------------------------
# Detectors
# ---------------------------------------------------------------------------


def _device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"


def _revision(repo: str) -> str:
    from huggingface_hub import HfApi

    return HfApi().model_info(repo).sha or ""


def run_lettuce(answers: list[Answer], device: str) -> tuple[dict[str, list[Unit]], dict, list[dict]]:
    import lettucedetect
    from lettucedetect.models.inference import HallucinationDetector

    revision = _revision(LETTUCE_MODEL)
    detector = HallucinationDetector(method="transformer", model_path=LETTUCE_MODEL, device=device,
                                     max_length=LETTUCE_MAX_LENGTH)
    tokenizer = detector.detector.tokenizer
    span_units, ctx_units, claim_units, raw = [], [], [], []
    truncated = 0
    started = time.time()
    for a in answers:
        offsets = [(c.start, c.end) for c in a.claims]
        gold = [not c.supported for c in a.claims]
        n_tokens = len(tokenizer(a.prompt, a.response)["input_ids"])
        truncated += n_tokens > LETTUCE_MAX_LENGTH

        spans = detector.detector.predict_prompt(a.prompt, a.response, output_format="spans")
        mapped = claims_from_spans(offsets, spans)
        span_units.append(Unit(a.answer_id, gold, [m[0] for m in mapped], [m[1] for m in mapped],
                               a.hallucinated, any(m[0] for m in mapped),
                               max((m[1] for m in mapped), default=0.0)))

        ctx_spans = detector.predict(context=[a.context], question=None, answer=a.response, output_format="spans")
        ctx_mapped = claims_from_spans(offsets, ctx_spans)
        ctx_units.append(Unit(a.answer_id, gold, [m[0] for m in ctx_mapped], [m[1] for m in ctx_mapped],
                              a.hallucinated, any(m[0] for m in ctx_mapped),
                              max((m[1] for m in ctx_mapped), default=0.0)))

        per_claim = [any_span(detector.detector.predict_prompt(a.prompt, c.text, output_format="spans"))
                     for c in a.claims]
        claim_units.append(Unit(a.answer_id, gold, [p[0] for p in per_claim], [p[1] for p in per_claim],
                                a.hallucinated, any(p[0] for p in per_claim),
                                max((p[1] for p in per_claim), default=0.0)))
        raw.append({"answer_id": a.answer_id, "prompt_tokens": n_tokens, "spans": spans, "ctx_spans": ctx_spans,
                    "per_claim": [{"flag": f, "confidence": s} for f, s in per_claim]})
    meta = {"model": LETTUCE_MODEL, "revision": revision, "package_version": getattr(lettucedetect, "__version__",
            _dist_version("lettucedetect")), "device": device, "max_length": LETTUCE_MAX_LENGTH,
            "answers_truncated": int(truncated), "seconds": round(time.time() - started, 1)}
    systems = {"lettucedetect/span": span_units, "lettucedetect/span-ctx": ctx_units,
               "lettucedetect/per-claim": claim_units}
    return systems, meta, raw


def run_hhem(answers: list[Answer], device: str) -> tuple[dict[str, list[Unit]], dict, list[dict]]:
    import torch
    from transformers import AutoModelForSequenceClassification

    revision = _revision(HHEM_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(HHEM_MODEL, trust_remote_code=True,
                                                               revision=revision)
    model.to(device).eval()
    started = time.time()

    def consistency(premise: str, hypothesis: str) -> float:
        with torch.no_grad():
            return float(model.predict([(premise, hypothesis)])[0])

    claim_units, answer_units, raw = [], [], []
    for a in answers:
        scores = [consistency(a.context, c.text) for c in a.claims]
        whole = consistency(a.context, a.response)
        gold = [not c.supported for c in a.claims]
        pred = [s < THRESHOLD for s in scores]
        claim_units.append(Unit(a.answer_id, gold, pred, [1 - s for s in scores], a.hallucinated, any(pred),
                                max(1 - s for s in scores)))
        answer_units.append(Unit(a.answer_id, gold, None, None, a.hallucinated, whole < THRESHOLD, 1 - whole))
        raw.append({"answer_id": a.answer_id, "claim_consistency": scores, "answer_consistency": whole})
    meta = {"model": HHEM_MODEL, "revision": revision, "tokenizer": HHEM_TOKENIZER,
            "tokenizer_revision": _revision(HHEM_TOKENIZER), "device": device, "threshold": THRESHOLD,
            "premise": "the Block B context string (same as Jev)", "seconds": round(time.time() - started, 1)}
    return {"hhem/claim": claim_units, "hhem/answer": answer_units}, meta, raw


def _dist_version(name: str) -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version(name)
    except PackageNotFoundError:
        return ""


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def _fmt(entry: dict, key: str) -> str:
    value = entry["point"].get(key)
    if value is None:
        return "—"
    ci = entry["ci95"].get(key)
    return f"{value:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]" if ci else f"{value:.3f}"


def _num(entry: dict, key: str) -> str:
    value = entry["point"].get(key)
    return "—" if value is None else f"{value:.3f}"


def render_markdown(result: dict) -> str:
    stats = result["systems"]
    jev = result["jev_model"]
    llms = [name for name in stats if result["kinds"][name] == "llm"]
    best_llm = max(llms, key=lambda n: stats[n]["point"]["claim_f1"]) if llms else None
    headline = [HEADLINE_LETTUCE, "hhem/claim", jev] + ([best_llm] if best_llm else [])
    headline = [name for name in headline if name in stats]

    lines = [
        "# A5 task-specific baselines (roadmap 1.4)", "",
        f"Items: {result['items']['answers']} answers / {result['items']['claims']} claims "
        f"({result['items']['hallucinated_answers']} hallucinated answers, "
        f"{result['items']['unsupported_claims']} unsupported claims), the Block B A5 test subset. "
        "Positive class = unsupported / hallucinated. Answer = hallucinated when any claim is unsupported. "
        f"Threshold {THRESHOLD} fixed in advance (no tuning on test). 95% CIs resample answers "
        f"({N_BOOTSTRAP} draws, seed {SEED}); Δ is paired against Jev on the same draws. "
        "Jev and LLM rows are re-scored from the Block B V1 logs with invalid outputs counted as wrong; "
        "their claim F1 matches results/blockB/report.md.", "",
        "## Headline", "",
        "| system | claim F1 [95% CI] | Δ claim F1 vs Jev [95% CI] | answer F1 [95% CI] "
        "| Δ answer F1 vs Jev [95% CI] |",
        "|---|---|---|---|---|",
    ]
    for name in headline:
        diff = stats[name].get("minus_" + jev, {})
        cells = []
        for key in ("claim_f1", "answer_f1"):
            d = diff.get(key)
            cells.append(f"{d['delta']:+.3f} [{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}]" if d else "—")
        lines.append(f"| {name} | {_fmt(stats[name], 'claim_f1')} | {cells[0]} | "
                     f"{_fmt(stats[name], 'answer_f1')} | {cells[1]} |")
    lines += ["", "## All systems", "",
              "| system | kind | claim F1 [95% CI] | P | R | Acc | AUROC | answer F1 [95% CI] | P | R | Acc |",
              "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    order = [n for n in stats if result["kinds"][n] == "detector"] + [jev] + sorted(llms)
    for name in order:
        e = stats[name]
        lines.append(f"| {name} | {result['kinds'][name]} | {_fmt(e, 'claim_f1')} | "
                     f"{_num(e, 'claim_precision')} | "
                     f"{_num(e, 'claim_recall')} | {_num(e, 'claim_accuracy')} | {_fmt(e, 'claim_auroc')} | "
                     f"{_fmt(e, 'answer_f1')} | {_num(e, 'answer_precision')} | {_num(e, 'answer_recall')} | "
                     f"{_num(e, 'answer_accuracy')} |")
    lines += ["", "## Notes", ""] + [f"- {note}" for note in result["notes"]]
    lines += ["", "## Models", ""]
    for name, meta in result["detectors"].items():
        lines.append(f"- {name}: `{json.dumps(meta)}`")
    return "\n".join(lines) + "\n"


def _notes(result: dict) -> list[str]:
    notes = [
        "Headline LettuceDetect mapping is `span`: the whole answer is scored once and a claim is unsupported "
        "when a predicted span overlaps its sentence. This is the input the model was trained on (RAGTruth "
        "source prompt + full response) and mirrors how the gold claim labels are built from RAGTruth spans. "
        "`per-claim` strips each sentence of its neighbours, which the token classifier never saw in training.",
        "`span-ctx` swaps the RAGTruth prompt for the context string Jev and the LLMs received (for QA and "
        "Data2txt that is the JSON-dumped source_info, without the task instruction).",
        "LettuceDetect was fine-tuned on the RAGTruth train split. These items are RAGTruth test responses, "
        "and RAGTruth splits by source (no source_id is in both splits), but the detector is in-domain: same "
        "generators, prompts and annotation guidelines. No prompt or threshold was tuned on these items "
        "for any row.",
        "HHEM premise is the same context string Jev saw; hypothesis is the claim sentence (`hhem/claim`) or the "
        "whole answer (`hhem/answer`, answer-level only). Threshold 0.5 is the model card's.",
        "AUROC for LettuceDetect uses the maximum span confidence over a claim (0 when no span overlaps), so it "
        "is a coarse ranking; HHEM uses 1 − consistency; LLMs use 1 − P(supported).",
        "HHEM inputs run past the flan-t5 tokenizer's nominal 512 tokens (transformers warns); HHEM-2.1-open "
        "is documented as unbounded-length (T5 relative positions) and its `predict` does not truncate.",
    ]
    lt = result["detectors"].get("lettucedetect", {})
    if lt.get("answers_truncated"):
        notes.append(f"{lt['answers_truncated']} answers exceeded {LETTUCE_MAX_LENGTH} tokens in the prompt "
                     "format and were truncated by `predict_prompt`.")
    for model, check in result["log_checks"].items():
        if check["missing"] or check["extra"] or check["gold_disagreements"]:
            notes.append(f"{model}: {check['missing']} missing / {check['extra']} extra items, "
                         f"{check['gold_disagreements']} gold disagreements vs the reloaded subset.")
    return notes


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-dir", type=Path, default=None, help="RAGTruth dataset directory")
    parser.add_argument("--skip", choices=["lettucedetect", "hhem"], action="append", default=[])
    parser.add_argument("--device", default=None)
    args = parser.parse_args(argv)

    settings = get_settings()
    source_dir = args.source_dir or default_source_dir(settings)
    answers = load_answers(source_dir, settings)
    logged, checks = logged_units(settings, answers)
    from jevbench.engine.budget import block_b_config

    jev_model = block_b_config()["jev"]["id"]
    device = args.device or _device()

    systems: dict[str, list[Unit]] = {}
    kinds: dict[str, str] = {}
    detectors: dict[str, dict] = {}
    raw: dict[str, list[dict]] = {}
    errors: dict[str, str] = {}
    for name, runner in (("lettucedetect", run_lettuce), ("hhem", run_hhem)):
        if name in args.skip:
            continue
        try:
            got, meta, raw[name] = runner(answers, device)
        except Exception as exc:  # report why a detector could not run instead of dropping it silently
            errors[name] = f"{type(exc).__name__}: {exc}"
            continue
        systems.update(got)
        kinds.update({key: "detector" for key in got})
        detectors[name] = meta
    for model, units in logged.items():
        systems[model] = units
        kinds[model] = "jev" if model == jev_model else "llm"

    stats = bootstrap(systems, reference=jev_model)
    result = {
        "role": ROLE,
        "split": "test",
        "jev_model": jev_model,
        "threshold": THRESHOLD,
        "bootstrap": {"draws": N_BOOTSTRAP, "seed": SEED, "unit": "answer"},
        "items": {"answers": len(answers), "claims": sum(len(a.claims) for a in answers),
                  "hallucinated_answers": sum(a.hallucinated for a in answers),
                  "unsupported_claims": sum(not c.supported for a in answers for c in a.claims),
                  "by_task_type": {t: sum(a.task_type == t for a in answers)
                                   for t in sorted({a.task_type for a in answers})}},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "torch": _dist_version("torch"), "transformers": _dist_version("transformers"),
                        "lettucedetect": _dist_version("lettucedetect")},
        "detectors": detectors,
        "detector_errors": errors,
        "kinds": kinds,
        "systems": stats,
        "log_checks": checks,
        "predictions": {
            name: [{"answer_id": u.answer_id, "claim_unsupported_gold": u.gold, "claim_unsupported_pred": u.pred,
                    "claim_score": u.score, "answer_pred": u.answer_pred, "answer_score": u.answer_score}
                   for u in units]
            for name, units in systems.items() if kinds[name] == "detector"
        },
        "raw": raw,
    }
    result["notes"] = _notes(result) + [f"{k} failed: {v}" for k, v in errors.items()]

    out_dir = settings.results_dir / "faz1"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "a5_baselines.json").write_text(json.dumps(result, indent=2, default=float) + "\n")
    (out_dir / "a5_baselines.md").write_text(render_markdown(result))
    print(render_markdown(result))


if __name__ == "__main__":
    main()

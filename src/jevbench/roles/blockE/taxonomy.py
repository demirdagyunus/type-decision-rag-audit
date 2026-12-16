"""Error classes from the plan, counted against the labeled set. No new model calls."""

from dataclasses import dataclass

from jevbench.data.types import QAExample
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.replay import _size


@dataclass
class Taxonomy:
    filter_scored: int
    false_positive_relevance: float
    false_negative_relevance: float
    supporting_never_scored: float
    false_abstention: float
    missed_hallucination: float
    wrong_routing: float
    confident_wrong: float


def _rate(hits: int, total: int) -> float:
    return hits / total if total else 0.0


def classify(
    rows: list[CallLog],
    examples: list[QAExample],
    *,
    confidence_cutoff: float = 0.8,
) -> Taxonomy:
    by_id = {ex.example_id: ex for ex in examples}
    filters = [
        row for row in rows
        if row.role == "filter" and row.variant == "P5" and _size(row.run_id) == "large" and row.valid_output
    ]
    scored_supporting = 0
    scored_other = 0
    false_positive = 0
    false_negative = 0
    seen: dict[str, set[str]] = {}
    for row in filters:
        question = str(row.meta.get("question_id") or "")
        example = by_id.get(question)
        doc_id = str(row.meta.get("doc_id") or "")
        if example is None or not doc_id:
            continue
        seen.setdefault(question, set()).add(doc_id)
        probability = float(row.meta.get("positive_prob") or 0.0)
        if doc_id in example.supporting_ids:
            scored_supporting += 1
            if probability < 0.5:
                false_negative += 1
        else:
            scored_other += 1
            if probability >= 0.5:
                false_positive += 1

    supporting_total = 0
    missed = 0
    for example in examples:
        if not example.answerable:
            continue
        supporting_total += len(example.supporting_ids)
        missed += sum(1 for doc_id in example.supporting_ids if doc_id not in seen.get(example.example_id, set()))

    traces = {
        (row.variant, _size(row.run_id), str(row.meta.get("question_id") or row.example_id)): row
        for row in rows if row.role == "trace"
    }
    answerable = [ex for ex in examples if ex.answerable]
    false_abstain = 0
    for example in answerable:
        trace = traces.get(("P5", "large", example.example_id))
        if trace is not None and trace.meta.get("abstained"):
            false_abstain += 1

    judged = [
        row for row in rows
        if row.role == "trace" and row.variant == "P8" and _size(row.run_id) == "large"
        and row.meta.get("answerable") and row.meta.get("faithful") is not None and not row.meta.get("abstained")
    ]
    missed_hallucination = sum(bool(row.meta.get("faithful")) and float(row.meta.get("em") or 0.0) == 0.0
                               for row in judged)

    wrong_route = 0
    routed = 0
    for example in answerable:
        route = traces.get(("P6", "routed", example.example_id))
        if route is None or route.meta.get("routed_to") != "small":
            continue
        routed += 1
        large = traces.get(("P5", "large", example.example_id))
        small = traces.get(("P5", "small", example.example_id))
        if large is None or small is None:
            continue
        if float(large.meta.get("em") or 0.0) == 1.0 and float(small.meta.get("em") or 0.0) == 0.0:
            wrong_route += 1

    abstentions = [
        row for row in rows
        if row.role == "abstain" and row.variant == "P5" and _size(row.run_id) == "large" and row.valid_output
    ]
    confident = 0
    for row in abstentions:
        example = by_id.get(str(row.meta.get("question_id") or row.example_id))
        probability = row.probabilities.get("true") if row.probabilities else None
        if example is None or probability is None:
            continue
        sure = probability >= confidence_cutoff or probability <= 1 - confidence_cutoff
        predicted = probability >= 0.5
        if sure and predicted != bool(example.answerable):
            confident += 1

    return Taxonomy(
        filter_scored=len(filters),
        false_positive_relevance=_rate(false_positive, scored_other),
        false_negative_relevance=_rate(false_negative, scored_supporting),
        supporting_never_scored=_rate(missed, supporting_total),
        false_abstention=_rate(false_abstain, len(answerable)),
        missed_hallucination=_rate(missed_hallucination, len(judged)),
        wrong_routing=_rate(wrong_route, routed),
        confident_wrong=_rate(confident, len(abstentions)),
    )

"""DecisionItems for the three A3 subtasks."""

from jevbench.data.types import QAExample
from jevbench.engine.types import DecisionItem, QuestionSpec


def retrieval_items(examples: list[QAExample], needs_retrieval: dict[str, bool]) -> list[DecisionItem]:
    return [
        DecisionItem(
            example_id=ex.example_id,
            dataset=ex.dataset,
            state={"question": ex.question},
            gold=needs_retrieval[ex.example_id],
            stratum=ex.stratum,
        )
        for ex in examples
    ]


def query_type_items(examples: list[QAExample], label: str, order: int = 0) -> list[DecisionItem]:
    """`order` records which option permutation this copy belongs to (A3b robustness)."""
    return [
        DecisionItem(
            example_id=f"{ex.example_id}#order{order}",
            dataset=ex.dataset,
            state={"question": ex.question},
            gold=label,
            stratum=ex.stratum,
            meta={"base_id": ex.example_id, "order": order},
        )
        for ex in examples
    ]


def permuted_spec(spec: QuestionSpec, order: int) -> QuestionSpec:
    """Rotate the choice options. Jev 1.13 is known to favour the first option, so A3b
    runs each item under more than one order and reports how often the decision flips."""
    assert isinstance(spec.criteria, dict)
    keys = list(spec.criteria)
    rotated = keys[order % len(keys):] + keys[:order % len(keys)]
    return QuestionSpec(
        name=spec.name, type=spec.type, instructions=spec.instructions, version=spec.version,
        criteria={key: spec.criteria[key] for key in rotated},
    )


def tier_items(examples: list[QAExample]) -> list[DecisionItem]:
    """Generator-tier decisions are logged in Block A and scored later in Block C (P6),
    once the end-to-end runs show which tier actually answered correctly."""
    return [
        DecisionItem(
            example_id=ex.example_id,
            dataset=ex.dataset,
            state={
                "question": ex.question,
                "context": [{"title": p.title, "text": p.text} for p in ex.passages],
            },
            gold=None,
            stratum=ex.stratum,
        )
        for ex in examples
    ]

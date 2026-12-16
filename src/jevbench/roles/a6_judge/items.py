"""A6 items. Relevance items are the A2 items; faithfulness items collapse an answer's
claims into one response-level judgment for the frontier judge.
"""

from jevbench.data.types import GroundednessExample, RetrievalExample
from jevbench.engine.types import DecisionItem
from jevbench.roles.a2_filter.items import to_items as relevance_items


def graded_relevance_items(examples: list[RetrievalExample]) -> list[DecisionItem]:
    """TREC-COVID style graded judgments, for Spearman correlation."""
    items = []
    for example in examples:
        for passage in example.candidates:
            items.append(
                DecisionItem(
                    example_id=f"{example.query.query_id}::{passage.doc_id}",
                    dataset=example.dataset,
                    state={"question": example.query.text,
                           "passage": {"title": passage.title, "text": passage.text}},
                    gold=example.qrels.get(passage.doc_id, 0),
                    stratum=example.query.stratum,
                )
            )
    return items


def faithfulness_items(examples: list[GroundednessExample]) -> list[DecisionItem]:
    return [
        DecisionItem(
            example_id=ex.example_id,
            dataset=ex.dataset,
            state={"context": ex.context, "response": ex.response},
            gold=0 if ex.hallucinated else 3,
            stratum=ex.stratum,
            meta={"hallucinated": ex.hallucinated},
        )
        for ex in examples
    ]


__all__ = ["relevance_items", "graded_relevance_items", "faithfulness_items"]

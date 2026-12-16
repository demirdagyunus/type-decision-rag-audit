"""One DecisionItem per (query, candidate passage) pair."""

from jevbench.data.types import RetrievalExample
from jevbench.engine.types import DecisionItem


def to_items(examples: list[RetrievalExample]) -> list[DecisionItem]:
    items = []
    for example in examples:
        for rank, passage in enumerate(example.candidates, start=1):
            items.append(
                DecisionItem(
                    example_id=f"{example.query.query_id}::{passage.doc_id}",
                    dataset=example.dataset,
                    state={
                        "query": example.query.text,
                        "passage": {"title": passage.title, "text": passage.text},
                    },
                    gold=example.qrels.get(passage.doc_id, 0),
                    stratum=example.query.stratum,
                    meta={
                        "query_id": example.query.query_id,
                        "doc_id": passage.doc_id,
                        "first_stage_rank": rank,
                        "retriever": example.meta.get("retriever", ""),
                    },
                )
            )
    return items

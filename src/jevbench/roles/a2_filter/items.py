"""One DecisionItem per passage. Gold is whether the passage is a supporting fact."""

from jevbench.data.types import QAExample
from jevbench.engine.types import DecisionItem


def to_items(examples: list[QAExample]) -> list[DecisionItem]:
    items = []
    for example in examples:
        for passage in example.passages:
            items.append(
                DecisionItem(
                    example_id=f"{example.example_id}::{passage.doc_id}",
                    dataset=example.dataset,
                    state={
                        "question": example.question,
                        "passage": {"title": passage.title, "text": passage.text},
                    },
                    gold=passage.doc_id in example.supporting_ids,
                    stratum=example.stratum,
                    meta={
                        "query_id": example.example_id,
                        "doc_id": passage.doc_id,
                        "tokens": len(passage.text.split()),
                        "question_type": example.meta.get("type", ""),
                    },
                )
            )
    return items

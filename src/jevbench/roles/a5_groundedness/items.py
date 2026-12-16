"""One DecisionItem per claim. Claims of the same answer share a group key, so fan-out
sends the context once and asks about every claim in a single request.
"""

from jevbench.data.types import GroundednessExample
from jevbench.engine.types import DecisionItem


def to_items(examples: list[GroundednessExample], fanout: bool = True) -> list[DecisionItem]:
    items = []
    for example in examples:
        for index, claim in enumerate(example.claims):
            items.append(
                DecisionItem(
                    example_id=f"{example.example_id}#c{index}",
                    dataset=example.dataset,
                    state={"context": example.context, "claim": claim.text},
                    gold=claim.supported,
                    stratum=example.stratum,
                    group_key=example.example_id if fanout else "",
                    meta={
                        "answer_id": example.example_id,
                        "claim_index": index,
                        "hallucinated_answer": example.hallucinated,
                        "task_type": example.meta.get("task_type", ""),
                        "context_chars": len(example.context),
                    },
                )
            )
    return items

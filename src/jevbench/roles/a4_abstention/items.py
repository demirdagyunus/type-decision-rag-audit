"""Two sources of answerability labels.

SQuAD 2.0 labels come from the dataset. The HotpotQA ablation builds them: the same
question with its supporting passages kept (answerable) and with them removed
(unanswerable), which mimics a retrieval miss.
"""

from dataclasses import replace

from jevbench.data.types import QAExample
from jevbench.engine.types import DecisionItem


def to_items(examples: list[QAExample]) -> list[DecisionItem]:
    return [
        DecisionItem(
            example_id=ex.example_id,
            dataset=ex.dataset,
            state={
                "question": ex.question,
                "context": [{"title": p.title, "text": p.text} for p in ex.passages],
            },
            gold=bool(ex.answerable),
            stratum=ex.stratum,
            meta={"n_passages": len(ex.passages)},
        )
        for ex in examples
    ]


def hotpot_ablation(examples: list[QAExample]) -> list[QAExample]:
    """Pair each question with an answerable and an unanswerable context variant."""
    variants = []
    for ex in examples:
        variants.append(replace(ex, answerable=True, stratum="easy"))
        distractors = [p for p in ex.passages if p.doc_id not in ex.supporting_ids]
        variants.append(
            replace(
                ex,
                example_id=f"{ex.example_id}#no-gold",
                passages=distractors,
                supporting_ids=set(),
                answerable=False,
                stratum="unanswerable",
            )
        )
    return variants

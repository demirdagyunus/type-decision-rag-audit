"""A6 reuses the A2 and A5 questions for Jev and adds a frontier-LLM judge scale.

The frontier judge scores on a 0-3 scale, following the convention used by RAG evaluation
frameworks, so its scores can be correlated against graded human labels.
"""

from jevbench.engine.types import QuestionSpec
from jevbench.roles.a2_filter.questions import SPEC as RELEVANCE_SPEC
from jevbench.roles.a5_groundedness.questions import SPEC as FAITHFULNESS_SPEC

FRONTIER_RELEVANCE = QuestionSpec(
    name="relevance_grade",
    type="score",
    version="v1",
    instructions="How relevant is `passage` to `question`?",
    criteria=[
        "0: not relevant at all",
        "1: loosely related but not useful",
        "2: relevant, contains partial information",
        "3: directly answers the question",
    ],
)

FRONTIER_FAITHFULNESS = QuestionSpec(
    name="faithfulness_grade",
    type="score",
    version="v1",
    instructions="How faithfully is `response` supported by `context`?",
    criteria=[
        "0: mostly unsupported or contradictory",
        "1: some claims supported, several unsupported",
        "2: mostly supported, minor unsupported details",
        "3: fully supported by the context",
    ],
)

__all__ = ["RELEVANCE_SPEC", "FAITHFULNESS_SPEC", "FRONTIER_RELEVANCE", "FRONTIER_FAITHFULNESS"]

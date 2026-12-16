"""A1 question: how well does one passage answer the query, on a four-level scale.

The ranking score is the probability-weighted level index, so a passage Jev calls
"relevant" with high confidence outranks one it is unsure about.
"""

from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec(
    name="relevance",
    type="score",
    version="v1",
    instructions="How well does `passage` answer `query`?",
    criteria=[
        "not_relevant: the passage is about something else and does not help answer the query",
        "partially: the passage touches the topic but does not contain the answer",
        "relevant: the passage contains information that answers part of the query",
        "highly_relevant: the passage directly answers the query",
    ],
)

# Multi-hop companion to SPEC. A bridge passage names the entity the answer hangs on
# without stating the answer, so the relevance scale alone ranks it low.
BRIDGE_SPEC = QuestionSpec(
    name="bridge_info",
    type="noul",
    version="v1",
    instructions=(
        "Does `passage` contain another piece of information, such as a bridge entity, "
        "that leads to the answer of `query`, even if it does not state the answer itself?"
    ),
    criteria={
        "true": "The passage gives a fact or names an entity that a reasoning step toward the answer needs.",
        "false": "The passage gives nothing that helps reach the answer.",
    },
)

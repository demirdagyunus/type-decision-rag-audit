"""A3 questions.

A3a asks whether a question needs external documents. A3b classifies the question as
simple or multi-hop. `unanswerable` is deliberately absent: without context it cannot be
decided from the question text, so it is measured in A4 instead.
"""

from jevbench.engine.types import QuestionSpec

NEEDS_RETRIEVAL = QuestionSpec(
    name="needs_retrieval",
    type="noul",
    version="v1",
    instructions="Does answering `question` require looking up external documents rather than general knowledge?",
    criteria={
        "true": "The answer depends on specific facts or entities unlikely to be known reliably.",
        "false": "The answer is common knowledge or follows from the question alone.",
    },
)

QUERY_TYPE = QuestionSpec(
    name="query_type",
    type="choice",
    version="v1",
    instructions="What kind of question is `question`?",
    criteria={
        "simple": "Answered by a single fact from one source.",
        "multi_hop": "Requires combining facts from two or more sources.",
    },
)

GENERATOR_TIER = QuestionSpec(
    name="generator_tier",
    type="choice",
    version="v1",
    instructions="Which model tier is sufficient to answer `question` given `context`?",
    criteria={
        "small": "A small model can answer correctly from the context.",
        "large": "The question needs a large model: multi-step reasoning, or hard synthesis.",
    },
)

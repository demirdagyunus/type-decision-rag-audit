"""A5 question: is one claim fully supported by the context?"""

from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec(
    name="claim_supported",
    type="noul",
    version="v1",
    instructions="Is `claim` fully supported by `context`?",
    criteria={
        "true": "Every piece of information in the claim is stated in or directly entailed by the context.",
        "false": "The claim contradicts the context or adds information the context does not contain.",
    },
)

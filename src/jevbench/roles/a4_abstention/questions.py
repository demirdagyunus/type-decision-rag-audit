"""A4 question: is the retrieved context enough to answer completely?"""

from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec(
    name="context_sufficient",
    type="noul",
    version="v1",
    instructions="Is `context` sufficient to answer `question` completely?",
    criteria={
        "true": "The context states everything the complete answer needs.",
        "false": "Answering completely would require information the context does not contain.",
    },
)

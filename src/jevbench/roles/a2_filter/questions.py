"""A2 question: does this passage carry information the answer needs?

The wording is explicit about multi-hop questions: a passage that supplies one hop but
not the whole answer is still relevant, because dropping it is the expensive error.
"""

from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec(
    name="contains_answer_info",
    type="noul",
    version="v1",
    instructions=(
        "Does `passage` contain information needed to answer `question`, "
        "possibly together with other passages?"
    ),
    criteria={
        "true": "The passage states a fact the answer depends on, even if other passages are also needed.",
        "false": "The passage is unrelated or adds nothing the answer uses.",
    },
)

# Evidence-loss experiment variant. The state adds `other_titles`, the titles of the other
# passages in the pool, so a passage that only links the question to one of them (a bridge
# entity) can be recognised as needed.
BRIDGE_AWARE_SPEC = QuestionSpec(
    name="contains_answer_info_bridge",
    type="noul",
    version="v1",
    instructions=(
        "Does `passage` contain information needed to answer `question`, possibly together "
        "with other passages? `other_titles` lists the other retrieved passages. A passage is "
        "needed when it names an entity that links the question to one of those passages, or "
        "when it is the passage such a link points to, even if it does not state the answer."
    ),
    criteria={
        "true": "The passage states a fact or bridge entity that a step of the answer depends on.",
        "false": "The passage is unrelated and links to nothing the answer uses.",
    },
)

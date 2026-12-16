"""Question specs for Block B, one per role, plus the paraphrase and permutation variants.

The base spec is the one Block A used, so Jev's reused rows and the new LLM rows answer
the same question. Paraphrases change the wording only; the criteria stay fixed.
"""

from jevbench.engine.types import QuestionSpec
from jevbench.roles.a1_rerank.questions import SPEC as A1
from jevbench.roles.a2_filter.questions import SPEC as A2
from jevbench.roles.a3_routing.items import permuted_spec
from jevbench.roles.a3_routing.questions import NEEDS_RETRIEVAL as A3A
from jevbench.roles.a3_routing.questions import QUERY_TYPE as A3B
from jevbench.roles.a4_abstention.questions import SPEC as A4
from jevbench.roles.a5_groundedness.questions import SPEC as A5

BASE_SPECS: dict[str, QuestionSpec] = {
    "a1_rerank": A1, "a2_filter": A2, "a3a": A3A, "a3b": A3B,
    "a4_abstention": A4, "a5_groundedness": A5,
}

PARAPHRASES: dict[str, list[str]] = {
    "a1_rerank": [
        "How well does `passage` answer `query`?",
        "Rate how useful `passage` is for answering `query`.",
        "Grade the relevance of `passage` to `query`.",
        "To what extent does `passage` contain the answer to `query`?",
        "Judge whether `passage` helps answer `query`, and how directly.",
    ],
    "a2_filter": [
        "Does `passage` contain information needed to answer `question`, possibly together with other passages?",
        "Does `passage` state any fact that the answer to `question` depends on?",
        "Would dropping `passage` risk losing information the answer needs?",
        "Does `passage` contribute anything required to answer `question`?",
        "Is `passage` one of the passages the answer to `question` draws on?",
    ],
    "a3a": [
        "Does answering `question` require looking up external documents rather than general knowledge?",
        "Can `question` be answered from common knowledge alone?",
        "Does `question` depend on specific facts that need to be looked up?",
        "Would a system need to retrieve documents to answer `question` reliably?",
        "Is `question` answerable without consulting any external source?",
    ],
    "a3b": [
        "What kind of question is `question`?",
        "How should `question` be classified?",
        "Which category best describes `question`?",
        "What reasoning pattern does `question` require?",
        "Which question type does `question` belong to?",
    ],
    "a4_abstention": [
        "Is `context` sufficient to answer `question` completely?",
        "Does `context` contain everything a complete answer to `question` needs?",
        "Can `question` be answered fully from `context` alone?",
        "Is any part of the answer to `question` missing from `context`?",
        "Would answering `question` completely require information beyond `context`?",
    ],
    "a5_groundedness": [
        "Is `claim` fully supported by `context`?",
        "Does `context` state or directly entail everything in `claim`?",
        "Is every part of `claim` backed by `context`?",
        "Does `claim` add anything that `context` does not support?",
        "Can `claim` be verified entirely from `context`?",
    ],
}


def spec_for(role: str) -> QuestionSpec:
    return BASE_SPECS[role]


def paraphrased_specs(role: str) -> list[QuestionSpec]:
    base = spec_for(role)
    return [
        QuestionSpec(
            name=base.name, type=base.type, instructions=wording, criteria=base.criteria,
            version=f"p{index}", system_prompt=base.system_prompt,
        )
        for index, wording in enumerate(PARAPHRASES[role], start=1)
    ]


def permuted_specs(role: str) -> list[QuestionSpec]:
    """Option-order variants. Noul has no order to permute, so it returns nothing."""
    base = spec_for(role)
    if base.type == "choice":
        assert isinstance(base.criteria, dict)
        return [permuted_spec(base, order) for order in range(1, len(base.criteria))]
    if base.type == "score":
        assert isinstance(base.criteria, list)
        return [QuestionSpec(
            name=base.name, type=base.type, instructions=base.instructions,
            criteria=list(reversed(base.criteria)), version="reversed",
        )]
    return []

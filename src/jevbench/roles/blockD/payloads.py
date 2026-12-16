"""Synthetic states sized in tokens, and the four decision primitives Block D sweeps."""

from jevbench.engine.types import QuestionSpec

QUERY = "What is the vessel's home port?"
GOLD_SENTENCE = "The registry lists the vessel's home port as Lisbon."
_UNIT = "The committee reviewed the harbour records and found no earlier mention of the vessel. "

NOUL = QuestionSpec(
    name="relevant", type="noul", version="d1",
    instructions="Does `chunks` contain information that answers `query`?",
    criteria={"true": "The chunks contain the answer.", "false": "They do not."},
)
CHOICE_2 = QuestionSpec(
    name="relevant", type="choice", version="d1",
    instructions="Does `chunks` answer `query`?",
    criteria={"no": "The chunks do not answer it.", "yes": "The chunks answer it."},
)
CHOICE_10 = QuestionSpec(
    name="relevant", type="choice", version="d1",
    instructions="How directly does `chunks` answer `query`?",
    criteria={f"level_{i}": f"Answer strength {i} of 9." for i in range(10)},
)
SCORE = QuestionSpec(
    name="relevance", type="score", version="d1",
    instructions="How well does this chunk answer `query`?",
    criteria=[
        "not_relevant: the chunk is about something else",
        "partial: the chunk shares the topic only",
        "relevant: the chunk contains part of the answer",
        "direct: the chunk states the answer",
    ],
)
SPECS = {"noul": NOUL, "choice2": CHOICE_2, "choice10": CHOICE_10, "score": SCORE}


def text_for_tokens(tokens: int) -> str:
    """About four characters per token, cut to the target so sweeps stay sized."""
    target = max(4, tokens * 4)
    repeats = max(1, target // len(_UNIT) + 1)
    return (_UNIT * repeats)[:target]


def chunks_for(count: int, tokens: int, gold_index: int | None = None) -> list[str]:
    texts = []
    for index in range(count):
        body = text_for_tokens(tokens)
        if index == gold_index:
            body = f"{GOLD_SENTENCE} {body}"
        else:
            body = f"Chunk {index}. {body}"
        texts.append(body)
    return texts


def state_for(chunks: list[str], query: str = QUERY) -> dict:
    return {"query": query, "chunks": [{"id": index, "text": text} for index, text in enumerate(chunks)]}


def questions_for(primitive: str, count: int) -> dict:
    spec = SPECS[primitive]
    if count == 1:
        question = spec.jev_question()
        return {spec.name: question}
    questions = {}
    for index in range(count):
        question = spec.jev_question()
        question["instructions"] = (
            f"{spec.instructions} This question is about item `{index}` in `chunks`."
        )
        questions[f"q{index}"] = question
    return questions

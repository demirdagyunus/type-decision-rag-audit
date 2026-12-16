"""Derive the A3a gold label: does the question need retrieval?

A small generator answers with no context. If its answer matches a gold short answer,
the question is treated as answerable from general knowledge and retrieval is not
required. The label depends on the chosen generator, which the report states explicitly.
Results are cached, so the generator is only paid for once.
"""

import json
import re
import string

from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.data.types import QAExample
from jevbench.settings import Settings, get_settings

PROMPT = (
    "Answer the question using only what you know. Reply with the short answer and nothing else.\n\n"
    "Question: {question}"
)


def _normalise(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    text = text.translate(str.maketrans("", "", string.punctuation))
    return " ".join(text.split())


def exact_match(prediction: str, answers: list[str]) -> bool:
    predicted = _normalise(prediction)
    return any(predicted == _normalise(answer) for answer in answers)


async def label_needs_retrieval(
    examples: list[QAExample],
    model: str,
    settings: Settings | None = None,
) -> dict[str, bool]:
    """Returns example id -> needs_retrieval, True when closed-book answering fails."""
    settings = settings or get_settings()
    cache_path = settings.cache_dir / "closed_book" / f"{model.replace('/', '__')}.json"
    cached: dict[str, bool] = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    pending = [ex for ex in examples if ex.example_id not in cached]
    if pending:
        async with OpenRouterChatClient(settings) as client:
            for example in pending:
                body = {
                    "model": model,
                    "messages": [{"role": "user", "content": PROMPT.format(question=example.question)}],
                    "temperature": 0,
                    "max_tokens": 32,
                }
                result = await client.complete(body)
                answer = ""
                if result.ok:
                    answer = result.body["choices"][0]["message"]["content"]
                cached[example.example_id] = not exact_match(answer, example.answers)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cached))

    return {ex.example_id: cached[ex.example_id] for ex in examples}

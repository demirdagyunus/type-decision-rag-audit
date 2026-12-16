"""V2: several decisions in one prompt.

The model returns `{"decisions": [{"item": <index>, "label": <enum>}, ...]}` with exactly
one entry per item. Items the response skips or duplicates are logged as invalid, so a
truncated batch is visible in the format-reliability numbers instead of silently dropped.
"""

import json
from typing import Any

from jevbench.engine.prompts import _state_text, _task_text
from jevbench.engine.types import DecisionItem, QuestionSpec

BATCH_INSTRUCTION = (
    "Decide each item in the `items` list separately. Return one entry per item, "
    "using its `item` number, in any order."
)


def batch_messages(spec: QuestionSpec, items: list[DecisionItem], style: str | None = None,
                   ) -> list[dict[str, str]]:
    numbered = [{"item": index, **_flatten(item.state)} for index, item in enumerate(items)]
    from jevbench.engine.prompts import PROMPT_STYLES

    system = PROMPT_STYLES[style] if style else spec.system_prompt
    user = (
        f"Items:\n{_state_text(numbered)}\n\n{_task_text(spec)}\n\n{BATCH_INSTRUCTION}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def batch_schema(spec: QuestionSpec, count: int) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "decisions": {
                "type": "array",
                "minItems": count,
                "maxItems": count,
                "items": {
                    "type": "object",
                    "properties": {
                        "item": {"type": "integer", "minimum": 0, "maximum": count - 1},
                        "label": {"type": "string", "enum": spec.labels},
                    },
                    "required": ["item", "label"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["decisions"],
        "additionalProperties": False,
    }


def _flatten(state: Any) -> dict[str, Any]:
    return state if isinstance(state, dict) else {"state": state}


def parse_batch_content(content: str, count: int) -> dict[int, str | None]:
    """Map item index to its label. Missing and duplicate indices map to None."""
    labels: dict[int, str | None] = {index: None for index in range(count)}
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, ValueError):
        return labels
    entries = parsed.get("decisions") if isinstance(parsed, dict) else None
    if not isinstance(entries, list):
        return labels
    seen: set[int] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        index = entry.get("item")
        if isinstance(index, int) and 0 <= index < count and index not in seen:
            seen.add(index)
            labels[index] = entry.get("label") if isinstance(entry.get("label"), str) else None
    return labels


def label_token_positions(logprobs_content: list[dict[str, Any]] | None, count: int,
                          ) -> list[list[dict[str, Any]] | None]:
    """Locate each decision's label value in the token stream.

    Structured output emits `"label"` as its own token followed by the value, so the
    n-th occurrence of that key marks the n-th decision's label. Returns one token
    window per item, or None where the stream gave no evidence.
    """
    positions: list[list[dict[str, Any]] | None] = [None] * count
    if not logprobs_content:
        return positions
    found = 0
    for index, token in enumerate(logprobs_content[:-1]):
        text = str(token.get("token", ""))
        if text.strip().strip('"') == "label":
            if found < count:
                positions[found] = logprobs_content[index + 1:index + 4]
            found += 1
    return positions

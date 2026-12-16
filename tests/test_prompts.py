from jevbench.engine.prompts import json_schema_for, messages_for
from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec(
    "query_type", "choice", "What kind of question is `question`?",
    {"simple": "one fact", "multi_hop": "several facts"},
)


def test_schema_enum_matches_criteria_order():
    schema = json_schema_for(SPEC)
    assert schema["properties"]["label"]["enum"] == ["simple", "multi_hop"]
    assert schema["required"] == ["label"]
    assert schema["additionalProperties"] is False


def test_prompt_lists_every_label():
    text = messages_for(SPEC, {"question": "who wrote it?"})[1]["content"]
    assert "simple" in text and "multi_hop" in text
    assert "who wrote it?" in text


def test_spec_hash_is_stable_and_sensitive():
    assert SPEC.spec_hash() == QuestionSpec(
        "query_type", "choice", "What kind of question is `question`?",
        {"simple": "one fact", "multi_hop": "several facts"},
    ).spec_hash()
    changed = QuestionSpec("query_type", "choice", "Different wording",
                           {"simple": "one fact", "multi_hop": "several facts"})
    assert changed.spec_hash() != SPEC.spec_hash()

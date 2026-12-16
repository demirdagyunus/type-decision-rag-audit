from jevbench.engine.batch import batch_schema, label_token_positions, parse_batch_content
from jevbench.engine.types import QuestionSpec

SPEC = QuestionSpec("kind", "choice", "What kind?", {"simple": "one", "multi_hop": "many"})


def test_schema_fixes_the_array_length():
    schema = batch_schema(SPEC, 3)
    decisions = schema["properties"]["decisions"]
    assert decisions["minItems"] == 3 and decisions["maxItems"] == 3
    assert decisions["items"]["properties"]["label"]["enum"] == ["simple", "multi_hop"]


def test_parse_marks_missing_and_duplicate_items_invalid():
    content = '{"decisions": [{"item": 0, "label": "simple"}, {"item": 0, "label": "multi_hop"}]}'
    labels = parse_batch_content(content, 2)
    assert labels[0] == "simple"
    assert labels[1] is None


def test_parse_rejects_malformed_json():
    assert parse_batch_content("not json", 2) == {0: None, 1: None}


def test_label_positions_follow_the_label_keys():
    stream = [
        {"token": '"label"'}, {"token": 'simple', "top_logprobs": []},
        {"token": '"label"'}, {"token": 'multi', "top_logprobs": []},
    ]
    windows = label_token_positions(stream, 2)
    assert windows[0][0]["token"] == "simple"
    assert windows[1][0]["token"] == "multi"


def test_label_positions_are_none_without_logprobs():
    assert label_token_positions(None, 2) == [None, None]

from jevbench.clients.capabilities import ModelCaps, select_endpoint
from jevbench.clients.openrouter_chat import OpenRouterChatClient

SCHEMA = {"type": "object", "properties": {"label": {"type": "string"}}, "required": ["label"],
          "additionalProperties": False}


def _caps(**supports) -> ModelCaps:
    base = {"temperature": True, "seed": True, "logprobs": True, "top_logprobs": True,
            "reasoning": False, "structured_outputs": True}
    base.update(supports)
    return ModelCaps("m", "anthropic", None, 1.0, 5.0, base)


def test_body_drops_parameters_the_provider_rejects():
    caps = _caps(temperature=False, seed=False, logprobs=False)
    body = OpenRouterChatClient.build_body("m", [], SCHEMA, "decision", caps=caps, logprobs=True)
    assert "temperature" not in body
    assert "seed" not in body
    assert "logprobs" not in body
    assert body["response_format"]["type"] == "json_schema"


def test_body_keeps_parameters_the_provider_supports():
    body = OpenRouterChatClient.build_body("m", [], SCHEMA, "decision", caps=_caps(), logprobs=True)
    assert body["temperature"] == 0.0
    assert body["logprobs"] is True


def test_reasoning_mode_omit_sends_nothing():
    from jevbench.engine.llm_runner import reasoning_for

    caps = _caps(reasoning=True)
    caps.reasoning_mode = "omit"
    body = OpenRouterChatClient.build_body(
        "m", [], SCHEMA, "d", caps=caps, reasoning=reasoning_for("V1", caps),
    )
    assert "reasoning" not in body


def test_reasoning_mode_minimal_is_an_effort_value():
    from jevbench.engine.llm_runner import reasoning_for

    caps = _caps(reasoning=True)
    caps.reasoning_mode = "minimal"
    assert reasoning_for("V1", caps) == {"effort": "minimal", "exclude": True}


def test_reasoning_is_only_sent_when_supported():
    without = OpenRouterChatClient.build_body("m", [], SCHEMA, "d", caps=_caps(), reasoning={"effort": "low"})
    with_it = OpenRouterChatClient.build_body(
        "m", [], SCHEMA, "d", caps=_caps(reasoning=True), reasoning={"effort": "low"})
    assert "reasoning" not in without
    assert with_it["reasoning"] == {"effort": "low"}


def test_m1_model_selects_the_logprob_endpoint():
    endpoints = [
        {"provider_name": "cheap", "pricing": {"prompt": "0.0000001"},
         "supported_parameters": ["structured_outputs"]},
        {"provider_name": "logs", "pricing": {"prompt": "0.0000003"},
         "supported_parameters": ["structured_outputs", "logprobs"]},
    ]
    chosen = select_endpoint(endpoints, {"prob_method": "m1", "provider": ""})
    assert chosen["provider_name"] == "logs"


def test_configured_provider_wins_when_it_qualifies():
    endpoints = [
        {"provider_name": "logs", "pricing": {"prompt": "0.0000001"},
         "supported_parameters": ["structured_outputs", "logprobs"]},
        {"provider_name": "pinned", "pricing": {"prompt": "0.0000009"},
         "supported_parameters": ["structured_outputs", "logprobs"]},
    ]
    chosen = select_endpoint(endpoints, {"prob_method": "m1", "provider": "pinned"})
    assert chosen["provider_name"] == "pinned"

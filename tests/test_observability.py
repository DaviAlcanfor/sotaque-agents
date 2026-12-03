import re

from fastapi import Request

from agent_api.observability import LEARNER_ID_PATTERN, mask_request_url, request_attributes


def test_learner_ids_match_the_scrubbing_pattern() -> None:
    assert re.search(LEARNER_ID_PATTERN, "/v1/conversations/5511999998888/messages")
    assert re.search(LEARNER_ID_PATTERN, "/v1/conversations/123456789/audio")  # chatId
    assert not re.search(LEARNER_ID_PATTERN, "/v1/conversations/{user_id}/messages")


def test_route_arguments_never_reach_the_span() -> None:
    request = Request({"type": "http"})
    values: dict[str, list[dict[str, object]]] = {
        "values": [{"text": "Samedi je vais au cinéma"}],
        "errors": [],
    }
    invalid: dict[str, list[dict[str, object]]] = {
        "values": [],
        "errors": [{"loc": ["body", "text"], "type": "missing", "input": "segredo"}],
    }

    assert request_attributes(request, values) == {}
    assert request_attributes(request, invalid) == {
        "errors": [{"loc": ["body", "text"], "type": "missing"}]
    }


def test_learner_id_is_masked_in_url_attributes() -> None:
    class FakeSpan:
        def __init__(self) -> None:
            self.attributes: dict[str, object] = {
                "http.target": "/v1/conversations/5511999998888/audio",
                "http.method": "POST",
            }

        def set_attribute(self, key: str, value: object) -> None:
            self.attributes[key] = value

    span = FakeSpan()
    mask_request_url(span, {})  # type: ignore[arg-type]  # só usa attributes e set_attribute

    assert span.attributes["http.target"] == "/v1/conversations/***/audio"

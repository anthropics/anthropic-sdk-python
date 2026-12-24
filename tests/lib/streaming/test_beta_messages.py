from __future__ import annotations

import os
import sys
import json
import base64
import pathlib
import threading
from typing import Any, Set, Dict, List, Tuple, TypeVar, cast, get_args

import httpx2
import pytest
from respx import MockRouter

from anthropic import Anthropic, AsyncAnthropic
from anthropic._utils import assert_overloads_in_sync, assert_signatures_in_sync
from anthropic._compat import PYDANTIC_V1, get_model_fields
from anthropic.lib.middleware import BetaFallbackState, BetaRefusalFallbackMiddleware, _fallbacks
from anthropic.types.beta import BetaIncompleteContentBlock
from anthropic.types.beta.beta_message import BetaMessage
from anthropic.lib.streaming._beta_types import (
    BetaInputJsonEvent,
    BetaCompactionEvent,
    ParsedBetaMessageStreamEvent,
)
from anthropic.types.beta.beta_tool_param import BetaToolParam
from anthropic.resources.messages.messages import DEPRECATED_MODELS
from anthropic.lib.streaming._beta_messages import TRACKS_TOOL_INPUT, BetaMessageStream, BetaAsyncMessageStream
from anthropic.types.beta.beta_iterations_usage import BetaIterationsUsageItem
from anthropic.types.beta.beta_message_delta_usage import BetaMessageDeltaUsage
from anthropic.types.beta.beta_raw_message_delta_event import Delta as BetaRawMessageDelta, BetaRawMessageDeltaEvent

from .helpers import get_response, to_async_iter
from ..test_refusal_fallback_streaming import (
    PARAMS,
    STREAM_A,
    STREAM_B,
    FALLBACKS,
    FALLBACK_MODEL,
    sse_response,
    make_sync_client,
    make_async_client,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")
api_key = "my-anthropic-api-key"

sync_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
async_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)

_T = TypeVar("_T")


class WeatherTool:
    """Stands in for a `@beta_tool` / toolset object: `tools=` takes anything with a `to_dict()`."""

    def to_dict(self) -> BetaToolParam:
        return {"name": "get_weather", "description": "Weather lookup.", "input_schema": {"type": "object"}}


# Expected message fixtures
EXPECTED_BASIC_MESSAGE = {
    "id": "msg_4QpJur2dWWDjF6C758FbBw5vm12BaVipnK",
    "model": "claude-3-opus-latest",
    "role": "assistant",
    "stop_reason": "end_turn",
    "type": "message",
    "content": [{"type": "text", "text": "Hello there!"}],
    "usage": {"input_tokens": 11, "output_tokens": 6},
}

EXPECTED_BASIC_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_stop",
    "message_delta",
]

EXPECTED_TOOL_USE_MESSAGE = {
    "id": "msg_019Q1hrJbZG26Fb9BQhrkHEr",
    "model": "claude-sonnet-4-20250514",
    "role": "assistant",
    "stop_reason": "tool_use",
    "type": "message",
    "content": [
        {"type": "text", "text": "I'll check the current weather in Paris for you."},
        {
            "type": "tool_use",
            "caller": {"type": "direct"},
            "id": "toolu_01NRLabsLyVHZPKxbKvkfSMn",
            "name": "get_weather",
            "input": {"location": "Paris"},
        },
    ],
    "usage": {
        "input_tokens": 377,
        "output_tokens": 65,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "service_tier": "standard",
    },
}

EXPECTED_TOOL_USE_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_stop",
    "content_block_start",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_stop",
    "message_delta",
]

EXPECTED_INCOMPLETE_MESSAGE = {
    "id": "msg_01UdjYBBipA9omjYhicnevgq",
    "model": "claude-3-7-sonnet-20250219",
    "role": "assistant",
    "stop_reason": "max_tokens",
    "type": "message",
    "content": [
        {
            "type": "text",
            "text": "I'll create a comprehensive tax guide for someone with multiple W2s and save it in a file called taxes.txt. Let me do that for you now.",
        },
        {
            "type": "tool_use",
            "id": "toolu_01EKqbqmZrGRXy18eN7m9kvY",
            "name": "make_file",
            "input": {
                "filename": "taxes.txt",
                "lines_of_text": [
                    "# COMPREHENSIVE TAX GUIDE FOR INDIVIDUALS WITH MULTIPLE W-2s",
                    "",
                    "## INTRODUCTION",
                    "",
                ],
            },
        },
    ],
    "usage": {
        "input_tokens": 450,
        "output_tokens": 124,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "service_tier": "standard",
    },
}

EXPECTED_INCOMPLETE_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_stop",
    "content_block_start",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "content_block_delta",
    "input_json",
    "message_delta",
]

EXPECTED_COMPACTION_MESSAGE = {
    "id": "msg_01CompactionEncryptedContent01",
    "model": "claude-opus-4-7",
    "role": "assistant",
    "stop_reason": "end_turn",
    "type": "message",
    "content": [
        {
            "type": "compaction",
            "content": "Earlier conversation summarized.",
            "encrypted_content": "EpwBCioIDxgCEAEYASJALd_opaque_compaction_payload",
        },
        {"type": "text", "text": "Hello there!"},
    ],
    "usage": {"input_tokens": 30, "output_tokens": 8},
}

EXPECTED_COMPACTION_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    "content_block_delta",
    "compaction",
    "content_block_stop",
    "content_block_start",
    "content_block_delta",
    "text",
    "content_block_stop",
    "message_delta",
]


FOLLOW_UP_MESSAGE = {
    "id": "msg_01FollowUp",
    "type": "message",
    "role": "assistant",
    "model": "claude-sonnet-4-5",
    "content": [{"type": "text", "text": "It is sunny in Paris."}],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "usage": {"input_tokens": 400, "output_tokens": 10},
}

EXPECTED_TOOL_USE_PARAM = {
    "type": "tool_use",
    "id": "toolu_01NRLabsLyVHZPKxbKvkfSMn",
    "name": "get_weather",
    "input": {"location": "Paris"},
    "caller": {"type": "direct"},
}


def assert_message_matches(message: BetaMessage, expected: Dict[str, Any]) -> None:
    actual_message_json = message.model_dump_json(indent=2, exclude_none=True)

    assert json.loads(actual_message_json) == expected


def assert_basic_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert_message_matches(message, EXPECTED_BASIC_MESSAGE)
    assert [e.type for e in events] == EXPECTED_BASIC_EVENT_TYPES


def assert_unknown_events_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert_message_matches(message, EXPECTED_BASIC_MESSAGE)
    event_types: list[str] = [e.type for e in events]
    assert event_types == [
        "future_event",
        "content_block_stop",
        "message_start",
        "content_block_start",
        "content_block_delta",
        "text",
        "content_block_delta",
        "text",
        "content_block_delta",
        "text",
        "content_block_stop",
        "future_event",
        "message_delta",
        "message_stop",
        "future_event",
    ]
    assert events[0].to_dict() == {"type": "future_event", "usage": {"input_tokens": 99, "output_tokens": 99}}


def assert_tool_use_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert_message_matches(message, EXPECTED_TOOL_USE_MESSAGE)
    assert [e.type for e in events] == EXPECTED_TOOL_USE_EVENT_TYPES


def assert_incomplete_partial_input_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert_message_matches(message, EXPECTED_INCOMPLETE_MESSAGE)
    assert [e.type for e in events] == EXPECTED_INCOMPLETE_EVENT_TYPES


def assert_compaction_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert_message_matches(message, EXPECTED_COMPACTION_MESSAGE)
    assert [e.type for e in events] == EXPECTED_COMPACTION_EVENT_TYPES

    # the emitted compaction event must carry encrypted_content, not just the accumulated block
    compaction_events = [e for e in events if isinstance(e, BetaCompactionEvent)]
    assert len(compaction_events) == 1
    assert compaction_events[0].encrypted_content == "EpwBCioIDxgCEAEYASJALd_opaque_compaction_payload"


def assert_refusal_response(message: BetaMessage) -> None:
    assert message.stop_reason == "refusal"
    assert message.stop_details is not None
    assert message.stop_details.type == "refusal"
    assert message.stop_details.category == "cyber"
    assert message.stop_details.explanation == "This request was refused due to policy."


EXPECTED_FALLBACK_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    "content_block_stop",
    "content_block_start",
    "content_block_delta",
    "text",
    "content_block_stop",
    "message_delta",
]


def assert_fallback_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert [e.type for e in events] == EXPECTED_FALLBACK_EVENT_TYPES

    # `message_start` carried the declined model; the accumulated message must
    # be relabeled to the serving model from the fallback block
    assert message.model == "claude-sonnet-4-5"

    assert message.content[0].type == "fallback"

    text_block = message.content[1]
    assert text_block.type == "text"
    assert text_block.text == "Hello there!"


EXPECTED_SERVER_TOOL_USE_EVENT_TYPES = [
    "message_start",
    "content_block_start",
    *["content_block_delta", "input_json"] * 6,
    "content_block_stop",
    "content_block_start",
    "content_block_stop",
    "content_block_start",
    "content_block_delta",
    "citation",
    "content_block_delta",
    "text",
    "content_block_delta",
    "text",
    "content_block_stop",
    "message_delta",
]


def assert_server_tool_use_response(events: list[ParsedBetaMessageStreamEvent], message: BetaMessage) -> None:
    assert [e.type for e in events] == EXPECTED_SERVER_TOOL_USE_EVENT_TYPES

    server_tool_use = message.content[0]
    assert server_tool_use.type == "server_tool_use"
    assert server_tool_use.input == {"query": "anthropic claude release notes"}

    # input_json events must fire for server_tool_use blocks, not just client tool_use
    input_json_events = [e for e in events if isinstance(e, BetaInputJsonEvent)]
    assert [e.partial_json for e in input_json_events] == [
        "",
        '{"query": "',
        "anthropic cl",
        "aude re",
        "lease notes",
        '"}',
    ]
    assert input_json_events[-1].snapshot == {"query": "anthropic claude release notes"}


def assert_citations_response(events: list[ParsedBetaMessageStreamEvent]) -> None:
    snapshots = [event.snapshot for event in events if event.type == "citation"]
    assert [[citation.cited_text for citation in snapshot] for snapshot in snapshots] == [
        ["The sky is blue. "],
        ["The sky is blue. ", "Grass is green. "],
    ]


def assert_fallback_credit_response(message: BetaMessage) -> None:
    # `message_delta` carried `usage.fallback_credit`; the accumulated final
    # message must surface it rather than dropping it
    assert message.usage.fallback_credit is not None
    assert message.usage.fallback_credit.status.type == "redeemed"
    assert message.usage.output_tokens == 8


def assert_message_delta_fields_response(message: BetaMessage) -> None:
    # every field the final `message_delta` carried must land on the accumulated message
    assert message.container is not None
    assert message.container.id == "container_01AbCdEfGh"
    assert message.usage.output_tokens == 8
    assert message.usage.input_tokens == 40
    assert message.usage.cache_creation_input_tokens == 12
    assert message.usage.cache_read_input_tokens == 7
    assert message.usage.output_tokens_details is not None
    assert message.usage.output_tokens_details.thinking_tokens == 3
    assert message.usage.server_tool_use is not None
    assert message.usage.server_tool_use.web_search_requests == 1
    # never re-sent on `message_delta`, so these must survive from `message_start`
    assert message.usage.service_tier == "standard"
    assert message.usage.cache_creation is not None
    assert message.usage.cache_creation.ephemeral_5m_input_tokens == 10


def assert_context_management_response(message: BetaMessage) -> None:
    # `context_management` is a top-level key of the `message_delta` event and is
    # never sent on `message_start`, so the event is its only source
    assert message.context_management is not None
    applied_edit = message.context_management.applied_edits[0]
    assert applied_edit.type == "clear_tool_uses_20250919"
    assert applied_edit.cleared_tool_uses == 2
    assert applied_edit.cleared_input_tokens == 1500


# a `message_delta` array (mid-stream fallback) replaces the `message_start` value, even
# when empty, while a delta without the key must leave the `message_start` value in place
INPUT_TRANSFORMATIONS_CASES: List[Tuple[str, List[Dict[str, str]]]] = [
    (
        "input_transformations_delta_response.txt",
        [{"type": "thinking_dropped", "path": "messages.0.content.0", "reason": "model_binding_mismatch"}],
    ),
    (
        "input_transformations_start_only_response.txt",
        [{"type": "thinking_dropped", "path": "messages.0.content.0", "reason": "model_binding_mismatch"}],
    ),
    ("input_transformations_empty_delta_response.txt", []),
]


def assert_input_transformations_response(message: BetaMessage, expected: List[Dict[str, str]]) -> None:
    assert message.input_transformations is not None
    assert [entry.to_dict() for entry in message.input_transformations] == expected


class TestSyncMessages:
    @pytest.mark.respx(base_url=base_url)
    def test_basic_response(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("basic_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            billing_policy={"type": "billing_policy", "bill_to": "user_profile"},
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-opus-latest",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaMessageStream)

            assert_basic_response([event for event in stream], stream.get_final_message())

        sent = json.loads(respx_mock.calls.last.request.content)
        assert sent["billing_policy"] == {"type": "billing_policy", "bill_to": "user_profile"}
        assert respx_mock.calls.last.request.url.query == b""

    @pytest.mark.parametrize("client", [False], indirect=True)
    @pytest.mark.respx(base_url=base_url)
    def test_unknown_events_are_passed_through(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("unknown_events_response.txt"))
        )

        with client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-opus-latest",
        ) as stream:
            assert_unknown_events_response([event for event in stream], stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_tool_use(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("tool_use_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-sonnet-5-5",
            tools=[WeatherTool()],
        ) as stream:
            assert isinstance(cast(Any, stream), BetaMessageStream)

            assert_tool_use_response([event for event in stream], stream.get_final_message())

        assert json.loads(respx_mock.calls.last.request.content)["tools"] == [WeatherTool().to_dict()]

    @pytest.mark.respx(base_url=base_url)
    def test_tool_use_round_trip(self, respx_mock: MockRouter) -> None:
        route = respx_mock.post("/v1/messages").mock(
            side_effect=[
                httpx2.Response(200, content=get_response("tool_use_response.txt")),
                httpx2.Response(200, json=FOLLOW_UP_MESSAGE),
            ]
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "What is the weather in Paris?"}],
            model="claude-sonnet-5-5",
        ) as stream:
            message = stream.get_final_message()

        # accumulated blocks must be reusable as request params without leaking accumulator state
        sync_client.beta.messages.create(
            max_tokens=1024,
            messages=[
                {"role": "user", "content": "What is the weather in Paris?"},
                {"role": "assistant", "content": message.content},
                {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": "toolu_01NRLabsLyVHZPKxbKvkfSMn", "content": "Sunny"}
                    ],
                },
            ],
            model="claude-sonnet-5-5",
        )

        request_body = json.loads(route.calls.last.request.content)
        assert request_body["messages"][1]["content"][1] == EXPECTED_TOOL_USE_PARAM

    @pytest.mark.respx(base_url=base_url)
    def test_server_tool_use(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("server_tool_use_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_server_tool_use_response([event for event in stream], stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_citation_snapshot_excludes_later_citations(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("citations_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_citations_response([event for event in stream])

    @pytest.mark.respx(base_url=base_url)
    def test_context_manager(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200,
                headers={"request-id": "my-req-id", "anthropic-workspace-id": "wrkspc_123"},
                content=get_response("basic_response.txt"),
            )
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-opus-latest",
        ) as stream:
            assert not stream.response.is_closed
            assert stream.request_id == "my-req-id"
            assert stream.workspace_id == "wrkspc_123"

        # response should be closed even if the body isn't read
        assert stream.response.is_closed

    @pytest.mark.respx(base_url=base_url)
    def test_deprecated_model_warning_stream(self, respx_mock: MockRouter) -> None:
        for deprecated_model in DEPRECATED_MODELS:
            respx_mock.post("/v1/messages").mock(
                return_value=httpx2.Response(200, content=get_response("basic_response.txt"))
            )

            with pytest.warns(DeprecationWarning, match=f"The model '{deprecated_model}' is deprecated"):
                with sync_client.beta.messages.stream(
                    max_tokens=1024,
                    messages=[{"role": "user", "content": "Hello"}],
                    model=deprecated_model,
                ) as stream:
                    # Consume the stream to ensure the warning is triggered
                    stream.until_done()

    @pytest.mark.respx(base_url=base_url)
    def test_refusal_stop_details_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("refusal_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert_refusal_response(stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.filterwarnings("error")
    def test_message_stop_event_serialization(self, respx_mock: MockRouter) -> None:
        # trailing blank line terminates the final `message_stop` SSE so it is dispatched
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=iter([*get_response("basic_response.txt"), b"\n"]))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            stop_event = [event for event in stream][-1]

        assert stop_event.type == "message_stop"
        assert stop_event.message.content[0].type == "text"
        # must not emit `PydanticSerializationUnexpectedValue` warnings
        stop_event.model_dump()
        stop_event.model_dump_json()

    @pytest.mark.respx(base_url=base_url)
    def test_compaction(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("compaction_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaMessageStream)

            assert_compaction_response([event for event in stream], stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_fallback_relabels_model(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("fallback_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaMessageStream)

            assert_fallback_response([event for event in stream], stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_fallback_credit_usage_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("fallback_credit_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_fallback_credit_response(stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_message_delta_fields_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("message_delta_fields_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_message_delta_fields_response(stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    def test_context_management_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("context_management_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_context_management_response(stream.get_final_message())

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("fixture, expected", INPUT_TRANSFORMATIONS_CASES)
    def test_input_transformations_propagated(
        self, respx_mock: MockRouter, fixture: str, expected: List[Dict[str, str]]
    ) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, content=get_response(fixture)))

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_input_transformations_response(stream.get_final_message(), expected)

    @pytest.mark.respx(base_url=base_url)
    def test_incomplete_block_stops_in_its_incomplete_form(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("incomplete_then_fallback_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            events = [event for event in stream if event.type == "content_block_stop"]

        assert [(event.content_block.type, event.incomplete) for event in events] == [
            ("incomplete_tool_use", True),
            ("fallback", False),
            ("text", False),
        ]
        assert events[0].to_dict()["content_block"] == {
            "type": "incomplete_tool_use",
            "tool_use_id": "toolu_01",
            "name": "write_file",
            "partial_json": '{"path": "mig',
        }
        assert [block.type for block in stream.get_final_message().content] == ["fallback", "text"]
        assert stream.get_final_message().incomplete_content == []

    @pytest.mark.respx(base_url=base_url)
    def test_text_stream_skips_replayed_text(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("replayed_text_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert [text for text in stream.text_stream] == ["ee steps."]
            assert stream.get_final_text() == "Take three steps."

    @pytest.mark.respx(base_url=base_url)
    def test_events_carry_replayed(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("replayed_text_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            events = [event for event in stream if event.type == "text"]

        assert [(event.text, event.replayed) for event in events] == [("Take thr", True), ("ee steps.", False)]

    @pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
    @pytest.mark.respx(base_url=base_url)
    def test_incomplete_text_is_not_parsed(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=get_response("incomplete_text_response.txt"))
        )

        with sync_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
            output_format=list[str],
        ) as stream:
            assert stream.get_final_message().content == []


class TestAsyncMessages:
    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_file_input_is_read_when_the_stream_is_entered(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        route = respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("basic_response.txt")))
        )
        image = tmp_path / "image.png"
        image.write_bytes(b"image")
        loop_thread = threading.current_thread()
        read_on_loop_thread: list[bool] = []

        def observe(event: str, args: tuple[object, ...]) -> None:
            if event == "open" and args[0] == str(image):
                read_on_loop_thread.append(threading.current_thread() is loop_thread)

        sys.addaudithook(observe)

        manager = async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image}}
                    ],
                }
            ],
            model="claude-3-opus-latest",
        )
        # Creating the manager must not block the event loop on the file: the read is awaited once it is entered.
        assert read_on_loop_thread == []

        async with manager as stream:
            await stream.until_done()

        assert read_on_loop_thread == [False]
        sent = json.loads(route.calls.last.request.content)
        assert sent["messages"][0]["content"][0]["source"]["data"] == base64.b64encode(b"image").decode()

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_basic_response(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("basic_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            billing_policy={"type": "billing_policy", "bill_to": "user_profile"},
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-opus-5-5",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaAsyncMessageStream)

            assert_basic_response([event async for event in stream], await stream.get_final_message())

        sent = json.loads(respx_mock.calls.last.request.content)
        assert sent["billing_policy"] == {"type": "billing_policy", "bill_to": "user_profile"}
        assert respx_mock.calls.last.request.url.query == b""

    @pytest.mark.parametrize("async_client", [False], indirect=True)
    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_unknown_events_are_passed_through(
        self, async_client: AsyncAnthropic, respx_mock: MockRouter
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("unknown_events_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-opus-5-5",
        ) as stream:
            assert_unknown_events_response([event async for event in stream], await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_context_manager(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200,
                headers={"request-id": "my-req-id", "anthropic-workspace-id": "wrkspc_123"},
                content=to_async_iter(get_response("basic_response.txt")),
            )
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-opus-latest",
        ) as stream:
            assert not stream.response.is_closed
            assert stream.request_id == "my-req-id"
            assert stream.workspace_id == "wrkspc_123"

        # response should be closed even if the body isn't read
        assert stream.response.is_closed

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_deprecated_model_warning_stream(self, respx_mock: MockRouter) -> None:
        for deprecated_model in DEPRECATED_MODELS:
            respx_mock.post("/v1/messages").mock(
                return_value=httpx2.Response(200, content=to_async_iter(get_response("basic_response.txt")))
            )

            with pytest.warns(DeprecationWarning, match=f"The model '{deprecated_model}' is deprecated"):
                async with async_client.beta.messages.stream(
                    max_tokens=1024,
                    messages=[{"role": "user", "content": "Hello"}],
                    model=deprecated_model,
                ) as stream:
                    # Consume the stream to ensure the warning is triggered
                    await stream.get_final_message()

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_tool_use(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("tool_use_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-sonnet-5-5",
            tools=[WeatherTool()],
        ) as stream:
            assert isinstance(cast(Any, stream), BetaAsyncMessageStream)

            assert_tool_use_response([event async for event in stream], await stream.get_final_message())

        assert json.loads(respx_mock.calls.last.request.content)["tools"] == [WeatherTool().to_dict()]

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_server_tool_use(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("server_tool_use_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_server_tool_use_response([event async for event in stream], await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_citation_snapshot_excludes_later_citations(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("citations_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_citations_response([event async for event in stream])

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_incomplete_response(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200, content=to_async_iter(get_response("incomplete_partial_json_response.txt"))
            )
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-sonnet-5-5",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaAsyncMessageStream)

            assert_incomplete_partial_input_response(
                [event async for event in stream], await stream.get_final_message()
            )

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_refusal_stop_details_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("refusal_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert_refusal_response(await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.filterwarnings("error")
    async def test_message_stop_event_serialization(self, respx_mock: MockRouter) -> None:
        # trailing blank line terminates the final `message_stop` SSE so it is dispatched
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(iter([*get_response("basic_response.txt"), b"\n"])))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            stop_event = [event async for event in stream][-1]

        assert stop_event.type == "message_stop"
        assert stop_event.message.content[0].type == "text"
        # must not emit `PydanticSerializationUnexpectedValue` warnings
        stop_event.model_dump()
        stop_event.model_dump_json()

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_compaction(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("compaction_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaAsyncMessageStream)

            assert_compaction_response([event async for event in stream], await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_fallback_relabels_model(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("fallback_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-opus-4-7",
        ) as stream:
            assert isinstance(cast(Any, stream), BetaAsyncMessageStream)

            assert_fallback_response([event async for event in stream], await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_fallback_credit_usage_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("fallback_credit_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_fallback_credit_response(await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_message_delta_fields_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("message_delta_fields_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_message_delta_fields_response(await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_context_management_propagated(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("context_management_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_context_management_response(await stream.get_final_message())

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("fixture, expected", INPUT_TRANSFORMATIONS_CASES)
    async def test_input_transformations_propagated(
        self, respx_mock: MockRouter, fixture: str, expected: List[Dict[str, str]]
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response(fixture)))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert_input_transformations_response(await stream.get_final_message(), expected)

    @pytest.mark.asyncio
    @pytest.mark.respx(base_url=base_url)
    async def test_text_stream_skips_replayed_text(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, content=to_async_iter(get_response("replayed_text_response.txt")))
        )

        async with async_client.beta.messages.stream(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-5-5",
        ) as stream:
            assert [text async for text in stream.text_stream] == ["ee steps."]
            assert await stream.get_final_text() == "Take three steps."


def test_message_delta_fields_are_all_accumulated() -> None:
    # tripwire: handle a new field in accumulate_event, then list it here
    assert set(get_model_fields(BetaRawMessageDeltaEvent)) == {
        "context_management",
        "delta",
        "input_transformations",
        "type",
        "usage",
    }
    assert set(get_model_fields(BetaRawMessageDelta)) == {
        "container",
        "stop_details",
        "stop_reason",
        "stop_sequence",
    }
    assert set(get_model_fields(BetaMessageDeltaUsage)) == {
        "cache_creation_input_tokens",
        "cache_read_input_tokens",
        "fallback_credit",
        "input_tokens",
        "iterations",
        "output_tokens",
        "output_tokens_details",
        "server_tool_use",
    }


def test_incomplete_content_types_are_all_built() -> None:
    variants = get_args(get_args(BetaIncompleteContentBlock)[0])
    assert {get_args(v.__annotations__["type"])[0]: set(get_model_fields(v)) for v in variants} == {
        "incomplete_text": {"citations", "text", "type"},
        "incomplete_thinking": {"thinking", "type"},
        "incomplete_tool_use": {"caller", "name", "partial_json", "tool_use_id", "toolset_name", "type"},
        "incomplete_server_tool_use": {"caller", "name", "partial_json", "tool_use_id", "type"},
        "incomplete_mcp_tool_use": {"name", "partial_json", "server_name", "tool_use_id", "type"},
    }, "Handle the new type or field in `to_incomplete_content`, then list it here"


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
def test_stream_method_definition_in_sync(sync: bool) -> None:
    client: Anthropic | AsyncAnthropic = sync_client if sync else async_client
    assert_signatures_in_sync(
        client.beta.messages.create,
        client.beta.messages.stream,
        exclude_params={"stream", "output_format"},
    )


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
def test_parse_method_definition_in_sync(sync: bool) -> None:
    client: Anthropic | AsyncAnthropic = sync_client if sync else async_client
    assert_signatures_in_sync(
        client.beta.messages.create,
        client.beta.messages.parse,
        exclude_params={"stream", "output_format"},
    )


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
def test_tool_runner_method_definition_in_sync(sync: bool) -> None:
    client: Anthropic | AsyncAnthropic = sync_client if sync else async_client
    assert_overloads_in_sync(
        client.beta.messages.create,
        client.beta.messages.tool_runner,
        # `thread` also accepts `False` on the runner to opt out of message threads
        # A tool runner can't take `compaction`: every request of the loop would compact again.
        exclude_params={"stream", "tools", "max_iterations", "output_format", "thread", "compaction"},
    )


# go through all the ContentBlock types to make sure the type alias is up to date
# with any type that has an input property of type object
def test_tracks_tool_input_type_alias_is_up_to_date() -> None:
    if PYDANTIC_V1:
        pytest.skip("This test is only applicable for Pydantic v2")
    from pydantic import BaseModel

    from anthropic.types.beta.beta_content_block import BetaContentBlock

    content_block_union = get_args(BetaContentBlock)[0]

    content_block_types = get_args(content_block_union)

    types_with_input: Set[Any] = set()

    for block_type in content_block_types:
        if issubclass(block_type, BaseModel) and "input" in block_type.model_fields:
            types_with_input.add(block_type)

    tracked_types = TRACKS_TOOL_INPUT

    for block_type in types_with_input:
        assert block_type in tracked_types, (
            f"ContentBlock type {block_type.__name__} has an input property, "
            f"but is not included in TRACKS_TOOL_INPUT. You probably need to update the TRACKS_TOOL_INPUT type alias."
        )


def iteration(kind: str, input_tokens: int, output_tokens: int, **extra: Any) -> dict[str, Any]:
    return {
        "type": kind,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
        **extra,
    }


FIRST = iteration(
    "message",
    210_001,
    8,
    model=FALLBACK_MODEL,
    cache_read_input_tokens=17,
    cache_creation_input_tokens=23,
    cache_creation={"ephemeral_5m_input_tokens": 11, "ephemeral_1h_input_tokens": 12},
    future_detail={"source": "synthetic"},
)
FINAL = iteration("message", 31, 547)
COMPACTION = iteration("compaction", 205_000, 64)
ADVISOR = iteration("advisor_message", 50, 12, model="claude-sonnet-4-6")
COMPLETER = {**FINAL, "type": "fallback_message", "model": FALLBACK_MODEL}
AGGREGATE = {**COMPLETER, "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}}
LABELED_FINAL = {**FINAL, "model": FALLBACK_MODEL}
LABELED_COMPACTION = {**COMPACTION, "model": FALLBACK_MODEL}

USAGE_CASES = [
    pytest.param(None, [AGGREGATE], id="absent-breakdown"),
    pytest.param([], [AGGREGATE], id="empty-breakdown"),
    pytest.param([FINAL], [COMPLETER], id="single-sampling"),
    pytest.param([COMPLETER], [COMPLETER], id="reported-fallback-sampling"),
    pytest.param([FIRST, FINAL], [FIRST, COMPLETER], id="server-tool-loop"),
    pytest.param(
        [{key: value for key, value in FIRST.items() if key != "model"}, FINAL],
        [FIRST, COMPLETER],
        id="unlabeled-first-sampling",
    ),
    pytest.param([FIRST, FINAL, FINAL], [FIRST, LABELED_FINAL, COMPLETER], id="multiple-sampling"),
    pytest.param(
        [FIRST, COMPACTION, ADVISOR, FINAL],
        [FIRST, LABELED_COMPACTION, ADVISOR, COMPLETER],
        id="mixed-breakdown",
    ),
    pytest.param([FIRST, FINAL, COMPACTION], [FIRST, COMPLETER, LABELED_COMPACTION], id="trailing-compaction"),
    pytest.param(
        [{**ADVISOR, "model": None}, FINAL],
        [{**ADVISOR, "model": FALLBACK_MODEL}, COMPLETER],
        id="unlabeled-advisor",
    ),
    pytest.param(
        [{**FINAL, "model": "claude-opus-4-8-canonical"}],
        [{**COMPLETER, "model": "claude-opus-4-8-canonical"}],
        id="reported-model",
    ),
]


def serving_with_iterations(iterations: list[dict[str, Any]] | None) -> str:
    """Keep the synthetic serving wire, supplying an independently specified usage breakdown."""
    lines: list[str] = []
    for line in STREAM_B.splitlines(keepends=True):
        if line.startswith("data: "):
            event = json.loads(line[6:])
            if event["type"] == "message_delta":
                if iterations is None:
                    event["usage"].pop("iterations", None)
                else:
                    event["usage"]["iterations"] = iterations
                line = "data: " + json.dumps(event) + "\n"
        lines.append(line)
    return "".join(lines)


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("iterations, expected", USAGE_CASES)
def test_serving_usage_retains_each_iteration(
    respx_mock: MockRouter, iterations: list[dict[str, Any]] | None, expected: list[dict[str, Any]]
) -> None:
    respx_mock.post("/v1/messages").mock(
        side_effect=[sse_response(STREAM_A), sse_response(serving_with_iterations(iterations))]
    )
    with make_sync_client(middleware=[BetaRefusalFallbackMiddleware(FALLBACKS)]) as client, BetaFallbackState():
        with client.beta.messages.stream(**PARAMS) as stream:
            events = list(stream)
            message = stream.get_final_message()

    assert len(respx_mock.calls) == 2
    request = cast(httpx2.Request, respx_mock.calls[1][0])
    assert request.method == "POST"
    assert request.url.path == "/v1/messages"
    assert "fallback-credit-2026-07-01" in request.headers["anthropic-beta"]
    assert json.loads(request.content)["model"] == FALLBACK_MODEL
    delta = next(event for event in events if event.type == "message_delta")
    assert delta.usage.iterations is not None
    assert [entry.to_dict() for entry in delta.usage.iterations[1:]] == expected
    assert message.usage.iterations is not None
    assert [entry.to_dict() for entry in message.usage.iterations[1:]] == expected
    assert len([event for event in events if event.type == "message_start"]) == 1
    assert len([event for event in events if event.type == "message_stop"]) == 1
    assert message.stop_reason == "end_turn"
    assert message.usage.output_tokens == 547


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("iterations, expected", USAGE_CASES)
async def test_async_serving_usage_retains_each_iteration(
    respx_mock: MockRouter, iterations: list[dict[str, Any]] | None, expected: list[dict[str, Any]]
) -> None:
    respx_mock.post("/v1/messages").mock(
        side_effect=[sse_response(STREAM_A), sse_response(serving_with_iterations(iterations))]
    )
    with BetaFallbackState():
        async with make_async_client(middleware=[BetaRefusalFallbackMiddleware(FALLBACKS)]) as client:
            async with client.beta.messages.stream(**PARAMS) as stream:
                events = [event async for event in stream]
                message = await stream.get_final_message()

    assert len(respx_mock.calls) == 2
    request = cast(httpx2.Request, respx_mock.calls[1][0])
    assert request.method == "POST"
    assert request.url.path == "/v1/messages"
    assert "fallback-credit-2026-07-01" in request.headers["anthropic-beta"]
    assert json.loads(request.content)["model"] == FALLBACK_MODEL
    delta = next(event for event in events if event.type == "message_delta")
    assert delta.usage.iterations is not None
    assert [entry.to_dict() for entry in delta.usage.iterations[1:]] == expected
    assert message.usage.iterations is not None
    assert [entry.to_dict() for entry in message.usage.iterations[1:]] == expected
    assert len([event for event in events if event.type == "message_start"]) == 1
    assert len([event for event in events if event.type == "message_stop"]) == 1
    assert message.stop_reason == "end_turn"
    assert message.usage.output_tokens == 547


def test_serving_iteration_types_track_generated_union() -> None:
    variants = get_args(get_args(BetaIterationsUsageItem)[0])
    generated_types = {get_args(get_model_fields(variant)["type"].annotation)[0] for variant in variants}
    assert generated_types == {*_fallbacks.SAMPLING_ITERATION_TYPES, "compaction", "advisor_message"}, (
        "Update _serving_iteration_entries when the generated usage iteration variants change."
    )

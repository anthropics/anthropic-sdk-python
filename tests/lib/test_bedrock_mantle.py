from __future__ import annotations

import json
from typing import cast
from collections.abc import Callable, Awaitable
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter

from anthropic import (
    Omit,
    AnthropicBedrockMantle,
    AsyncAnthropicBedrockMantle,
    omit,
)
from anthropic._compat import PYDANTIC_V1

MANTLE_MESSAGES_URL = "https://bedrock-mantle.us-east-1.api.aws/anthropic/v1/messages"

MODEL = "anthropic.claude-sonnet-4-5"


class TestCopy:
    def test_copy_x_stainless_helper_header_appends(self) -> None:
        # `x-stainless-helper` accumulates across copies instead of being clobbered
        client = AnthropicBedrockMantle(
            api_key="test-key",
            aws_region="us-east-1",
            default_headers={"x-stainless-helper": "parent"},
        )
        copied = client.copy(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers["x-stainless-helper"] == "parent, child"

    def test_async_copy_x_stainless_helper_header_appends(self) -> None:
        # `x-stainless-helper` accumulates across copies instead of being clobbered
        client = AsyncAnthropicBedrockMantle(
            api_key="test-key",
            aws_region="us-east-1",
            default_headers={"x-stainless-helper": "parent"},
        )
        copied = client.copy(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers["x-stainless-helper"] == "parent, child"


MESSAGE = {
    "id": "msg_test",
    "type": "message",
    "role": "assistant",
    "model": MODEL,
    "content": [{"type": "text", "text": "Hello"}],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "usage": {"input_tokens": 1, "output_tokens": 1},
}

MESSAGE_SSE = "".join(
    f"event: {event['type']}\ndata: {json.dumps(event)}\n\n"
    for event in ({"type": "message_start", "message": MESSAGE}, {"type": "message_stop"})
)


def respond_with_message(request: httpx2.Request) -> httpx2.Response:
    if request.url.path.endswith("/count_tokens"):
        return httpx2.Response(200, json={"input_tokens": 1})
    if json.loads(request.content).get("stream"):
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=MESSAGE_SSE)
    return httpx2.Response(200, json=MESSAGE)


class MockRequestCall(Protocol):
    request: httpx2.Request


def sent_requests(respx_mock: MockRouter) -> list[httpx2.Request]:
    return [call.request for call in cast("list[MockRequestCall]", respx_mock.calls)]


def create(client: AnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    client.messages.create(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    )


def stream(client: AnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    with client.messages.stream(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ) as message_stream:
        message_stream.until_done()


def beta_stream(client: AnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    with client.beta.messages.stream(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ) as message_stream:
        message_stream.until_done()


def beta_parse(client: AnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    client.beta.messages.parse(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    )


def beta_tool_runner(client: AnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    client.beta.messages.tool_runner(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        tools=[],
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ).until_done()


async def async_stream(client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object) -> None:
    async with client.messages.stream(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ) as message_stream:
        await message_stream.until_done()


async def async_beta_stream(
    client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object
) -> None:
    async with client.beta.messages.stream(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ) as message_stream:
        await message_stream.until_done()


async def async_beta_parse(
    client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object
) -> None:
    await client.beta.messages.parse(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    )


async def async_beta_tool_runner(
    client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit, extra_body: object
) -> None:
    await client.beta.messages.tool_runner(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hi"}],
        model=MODEL,
        tools=[],
        user_profile_id=user_profile_id,
        extra_body=extra_body,
    ).until_done()


def create_batch(client: AnthropicBedrockMantle, user_profile_id: str | Omit) -> None:
    client.messages.batches.create(requests=[], user_profile_id=user_profile_id)


def beta_create_batch(client: AnthropicBedrockMantle, user_profile_id: str | Omit) -> None:
    client.beta.messages.batches.create(requests=[], user_profile_id=user_profile_id)


async def async_create_batch(client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit) -> None:
    await client.messages.batches.create(requests=[], user_profile_id=user_profile_id)


async def async_beta_create_batch(client: AsyncAnthropicBedrockMantle, user_profile_id: str | Omit) -> None:
    await client.beta.messages.batches.create(requests=[], user_profile_id=user_profile_id)


SendMessage = Callable[[AnthropicBedrockMantle, str | Omit, object], None]
AsyncSendMessage = Callable[[AsyncAnthropicBedrockMantle, str | Omit, object], Awaitable[None]]
SendBatch = Callable[[AnthropicBedrockMantle, str | Omit], None]
AsyncSendBatch = Callable[[AsyncAnthropicBedrockMantle, str | Omit], Awaitable[None]]

needs_pydantic_v2 = pytest.mark.skipif(PYDANTIC_V1, reason="parse and the tool runner need pydantic v2")

# The other methods' cases are in `tests/cloud_clients/test_bedrock_mantle.py`.
send_message = pytest.mark.parametrize(
    "send",
    [
        stream,
        beta_stream,
        pytest.param(beta_parse, marks=needs_pydantic_v2),
        pytest.param(beta_tool_runner, marks=needs_pydantic_v2),
    ],
)
async_send_message = pytest.mark.parametrize(
    "send",
    [
        async_stream,
        async_beta_stream,
        pytest.param(async_beta_parse, marks=needs_pydantic_v2),
        pytest.param(async_beta_tool_runner, marks=needs_pydantic_v2),
    ],
)


class TestUserProfileID:
    @pytest.fixture
    def client(self) -> AnthropicBedrockMantle:
        return AnthropicBedrockMantle(api_key="test-key", aws_region="us-east-1")

    @pytest.fixture
    def async_client(self) -> AsyncAnthropicBedrockMantle:
        return AsyncAnthropicBedrockMantle(api_key="test-key", aws_region="us-east-1")

    @send_message
    @pytest.mark.respx()
    def test_sent_in_body_instead_of_header(
        self, send: SendMessage, client: AnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)

        send(client, "uprof_test", None)

        [request] = sent_requests(respx_mock)
        assert json.loads(request.content)["user_profile_id"] == "uprof_test"
        assert "anthropic-user-profile-id" not in request.headers

    @async_send_message
    @pytest.mark.respx()
    async def test_async_sent_in_body_instead_of_header(
        self, send: AsyncSendMessage, async_client: AsyncAnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)

        await send(async_client, "uprof_test", None)

        [request] = sent_requests(respx_mock)
        assert json.loads(request.content)["user_profile_id"] == "uprof_test"
        assert "anthropic-user-profile-id" not in request.headers

    @pytest.mark.parametrize(
        ("user_profile_id", "sent"), [(omit, "uprof_default"), ("uprof_argument", "uprof_argument")]
    )
    @pytest.mark.respx()
    def test_client_default_header_is_sent_in_body_unless_the_request_names_one(
        self, user_profile_id: str | Omit, sent: str, client: AnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)
        client = client.with_options(default_headers={"Anthropic-User-Profile-Id": "uprof_default"})

        create(client, user_profile_id, None)

        [request] = sent_requests(respx_mock)
        assert json.loads(request.content)["user_profile_id"] == sent
        assert "anthropic-user-profile-id" not in request.headers

    @pytest.mark.parametrize(
        ("user_profile_id", "sent"), [(omit, "uprof_default"), ("uprof_argument", "uprof_argument")]
    )
    @pytest.mark.parametrize("send", [create_batch, beta_create_batch])
    @pytest.mark.respx()
    def test_batches_send_the_client_default_header_unless_the_request_names_one(
        self,
        send: SendBatch,
        user_profile_id: str | Omit,
        sent: str,
        client: AnthropicBedrockMantle,
        respx_mock: MockRouter,
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(return_value=httpx2.Response(200, json={}))
        client = client.with_options(default_headers={"Anthropic-User-Profile-Id": "uprof_default"})

        send(client, user_profile_id)

        [request] = sent_requests(respx_mock)
        assert request.headers["anthropic-user-profile-id"] == sent
        assert "user_profile_id" not in json.loads(request.content)

    @pytest.mark.parametrize(
        ("user_profile_id", "sent"), [(omit, "uprof_default"), ("uprof_argument", "uprof_argument")]
    )
    @pytest.mark.parametrize("send", [async_create_batch, async_beta_create_batch])
    @pytest.mark.respx()
    async def test_async_batches_send_the_client_default_header_unless_the_request_names_one(
        self,
        send: AsyncSendBatch,
        user_profile_id: str | Omit,
        sent: str,
        async_client: AsyncAnthropicBedrockMantle,
        respx_mock: MockRouter,
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(return_value=httpx2.Response(200, json={}))
        async_client = async_client.with_options(default_headers={"Anthropic-User-Profile-Id": "uprof_default"})

        await send(async_client, user_profile_id)

        [request] = sent_requests(respx_mock)
        assert request.headers["anthropic-user-profile-id"] == sent
        assert "user_profile_id" not in json.loads(request.content)

    @pytest.mark.respx()
    def test_client_workspace_id_is_kept(self, client: AnthropicBedrockMantle, respx_mock: MockRouter) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)
        client = client.with_options(default_headers={"Anthropic-Workspace-Id": "wrkspc_default"})

        client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "Hi"}], model=MODEL)
        client.messages.create(
            max_tokens=16, messages=[{"role": "user", "content": "Hi"}], model=MODEL, workspace_id="wrkspc_argument"
        )
        client.messages.batches.create(requests=[])

        default_request, argument_request, batch_request = sent_requests(respx_mock)
        assert default_request.headers["anthropic-workspace-id"] == "wrkspc_default"
        assert argument_request.headers["anthropic-workspace-id"] == "wrkspc_argument"
        assert batch_request.headers["anthropic-workspace-id"] == "wrkspc_default"

    @pytest.mark.respx()
    async def test_async_client_workspace_id_is_kept(
        self, async_client: AsyncAnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)
        async_client = async_client.with_options(default_headers={"Anthropic-Workspace-Id": "wrkspc_default"})

        await async_client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "Hi"}], model=MODEL)
        await async_client.messages.create(
            max_tokens=16, messages=[{"role": "user", "content": "Hi"}], model=MODEL, workspace_id="wrkspc_argument"
        )
        await async_client.messages.batches.create(requests=[])

        default_request, argument_request, batch_request = sent_requests(respx_mock)
        assert default_request.headers["anthropic-workspace-id"] == "wrkspc_default"
        assert argument_request.headers["anthropic-workspace-id"] == "wrkspc_argument"
        assert batch_request.headers["anthropic-workspace-id"] == "wrkspc_default"

    @pytest.mark.respx()
    def test_per_request_omit_keeps_the_client_default(
        self, client: AnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)
        client = client.with_options(default_headers={"Anthropic-User-Profile-Id": "uprof_default"})

        client.messages.create(
            max_tokens=16,
            messages=[{"role": "user", "content": "Hi"}],
            model=MODEL,
            extra_headers={"Anthropic-User-Profile-Id": omit},
        )
        client.messages.batches.create(requests=[], extra_headers={"Anthropic-User-Profile-Id": omit})

        message_request, batch_request = sent_requests(respx_mock)
        assert json.loads(message_request.content)["user_profile_id"] == "uprof_default"
        assert batch_request.headers["anthropic-user-profile-id"] == "uprof_default"

    @pytest.mark.respx()
    async def test_async_per_request_omit_keeps_the_client_default(
        self, async_client: AsyncAnthropicBedrockMantle, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__startswith=MANTLE_MESSAGES_URL).mock(side_effect=respond_with_message)
        async_client = async_client.with_options(default_headers={"Anthropic-User-Profile-Id": "uprof_default"})

        await async_client.messages.create(
            max_tokens=16,
            messages=[{"role": "user", "content": "Hi"}],
            model=MODEL,
            extra_headers={"Anthropic-User-Profile-Id": omit},
        )
        await async_client.messages.batches.create(requests=[], extra_headers={"Anthropic-User-Profile-Id": omit})

        message_request, batch_request = sent_requests(respx_mock)
        assert json.loads(message_request.content)["user_profile_id"] == "uprof_default"
        assert batch_request.headers["anthropic-user-profile-id"] == "uprof_default"

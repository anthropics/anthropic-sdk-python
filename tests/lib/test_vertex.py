from __future__ import annotations

import os
import json
from typing import Any, Dict, List, cast
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter
from google.auth.exceptions import RefreshError, TransportError
from google.oauth2.credentials import Credentials

from anthropic import (
    AnthropicVertex,
    APIConnectionError,
    AsyncAnthropicVertex,
    beta_tool,
    beta_async_tool,
)
from anthropic._compat import PYDANTIC_V1
from anthropic._constants import ANTHROPIC_API_VERSION
from anthropic._base_client import BaseClient

from .utils import LOST_CONNECTION_ANSWERS, low_retry_timeout, server_that_answers

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class MockRequestCall(Protocol):
    request: httpx2.Request


MODELS_URL = (
    "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/"
)
TOOL_RUNNER_URL = "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-haiku-4-5@20251001:rawPredict"


def _vertex_message(content: List[Dict[str, Any]], stop_reason: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_01",
            "type": "message",
            "role": "assistant",
            "model": "claude",
            "content": content,
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5},
        },
    )


def _tool_runner_responses() -> List[httpx2.Response]:
    return [
        _vertex_message(
            [{"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "Paris"}}],
            "tool_use",
        ),
        _vertex_message([{"type": "text", "text": "It is sunny in Paris."}], "end_turn"),
    ]


def _assert_tool_runner_calls(calls: List[MockRequestCall]) -> None:
    assert len(calls) == 2
    for call in calls:
        assert call.request.url == TOOL_RUNNER_URL
        assert call.request.headers["Authorization"] == "Bearer my-access-token"
        assert "anthropic-version" not in call.request.headers
        body = json.loads(call.request.content)
        assert "model" not in body and "stream" not in body and "output_format" not in body
        assert body["anthropic_version"] == ANTHROPIC_API_VERSION
    second = json.loads(calls[1].request.content)
    assert [m["role"] for m in second["messages"]] == ["user", "assistant", "user"]
    assert second["messages"][1]["content"][0]["type"] == "tool_use"
    assert second["messages"][2]["content"][0] == {
        "type": "tool_result",
        "tool_use_id": "toolu_01",
        "content": "sunny in Paris",
    }


class TestAnthropicVertex:
    client = AnthropicVertex(region="region", project_id="project", access_token="my-access-token")

    @pytest.mark.respx()
    def test_client_user_profile_id_is_kept(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__startswith=MODELS_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(default_headers={"anthropic-user-profile-id": "uprof_client"})

        client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert calls[0].request.headers["anthropic-user-profile-id"] == "uprof_client"

    def test_copy_x_stainless_helper_header_appends(self) -> None:
        # `x-stainless-helper` accumulates across copies instead of being clobbered
        client = AnthropicVertex(
            base_url=base_url,
            region="region",
            project_id="project",
            _strict_response_validation=True,
            default_headers={"x-stainless-helper": "parent"},
        )
        copied = client.copy(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers["x-stainless-helper"] == "parent, child"

    @pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
    @pytest.mark.respx()
    def test_beta_tool_runner_routes_through_raw_predict(self, respx_mock: MockRouter) -> None:
        @beta_tool
        def get_weather(city: str) -> str:
            """Get the weather.

            Args:
                city: city name
            """
            return f"sunny in {city}"

        respx_mock.post(url__startswith="https://region-aiplatform.googleapis.com/").mock(
            side_effect=_tool_runner_responses()
        )

        final = self.client.beta.messages.tool_runner(
            model="claude-haiku-4-5@20251001",
            max_tokens=256,
            messages=[{"role": "user", "content": "weather in Paris?"}],
            tools=[get_weather],
        ).until_done()

        assert final.stop_reason == "end_turn"
        _assert_tool_runner_calls(cast("list[MockRequestCall]", respx_mock.calls))

    def test_beta_messages_helpers_are_bound(self) -> None:
        for name in ("create", "parse", "stream", "tool_runner", "count_tokens"):
            assert callable(getattr(self.client.beta.messages, name))


def _credentials_to_refresh(token_server_url: str) -> Any:
    return Credentials(
        token=None,
        refresh_token="refresh-token",
        token_uri=f"{token_server_url}/token",
        client_id="client-id",
        client_secret="client-secret",
    )


REFUSAL = b'HTTP/1.1 400 Bad Request\r\nConnection: close\r\nContent-Length: 25\r\n\r\n{"error":"invalid_grant"}'


@pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
def test_token_request_that_loses_its_connection_raises_connection_error(
    monkeypatch: pytest.MonkeyPatch, answer: bytes
) -> None:
    monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", low_retry_timeout)

    with server_that_answers(answer) as (url, paths):
        client = AnthropicVertex(
            region="region", project_id="project", credentials=_credentials_to_refresh(url), max_retries=1
        )
        with pytest.raises(APIConnectionError) as exc_info:
            client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert str(exc_info.value) == "Could not reach 127.0.0.1 for an access token"
    assert isinstance(exc_info.value.__cause__, TransportError)
    assert exc_info.value.request.url == f"{url}/token"
    assert paths == ["/token", "/token"]


@pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
def test_token_connection_error_leaves_out_password(answer: bytes) -> None:
    with server_that_answers(answer) as (url, _):
        credentials = _credentials_to_refresh(url.replace("://", "://user:pw-dummy@"))
        client = AnthropicVertex(region="region", project_id="project", credentials=credentials, max_retries=0)
        with pytest.raises(APIConnectionError) as exc_info:
            client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert exc_info.value.request.url == f"{url}/token"
    assert "pw-dummy" not in str(exc_info.value)


def test_refused_token_request_keeps_its_error() -> None:
    with server_that_answers(REFUSAL) as (url, paths):
        client = AnthropicVertex(region="region", project_id="project", credentials=_credentials_to_refresh(url))
        with pytest.raises(RefreshError, match="invalid_grant"):
            client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert paths == ["/token"]


@pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
async def test_async_token_request_that_loses_its_connection_raises_connection_error(
    monkeypatch: pytest.MonkeyPatch, answer: bytes
) -> None:
    monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", low_retry_timeout)

    with server_that_answers(answer) as (url, paths):
        client = AsyncAnthropicVertex(
            region="region", project_id="project", credentials=_credentials_to_refresh(url), max_retries=1
        )
        with pytest.raises(APIConnectionError) as exc_info:
            await client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert str(exc_info.value) == "Could not reach 127.0.0.1 for an access token"
    assert isinstance(exc_info.value.__cause__, TransportError)
    assert exc_info.value.request.url == f"{url}/token"
    assert paths == ["/token", "/token"]


@pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
async def test_async_token_connection_error_leaves_out_password(answer: bytes) -> None:
    with server_that_answers(answer) as (url, _):
        credentials = _credentials_to_refresh(url.replace("://", "://user:pw-dummy@"))
        client = AsyncAnthropicVertex(region="region", project_id="project", credentials=credentials, max_retries=0)
        with pytest.raises(APIConnectionError) as exc_info:
            await client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert exc_info.value.request.url == f"{url}/token"
    assert "pw-dummy" not in str(exc_info.value)


async def test_async_refused_token_request_keeps_its_error() -> None:
    with server_that_answers(REFUSAL) as (url, paths):
        client = AsyncAnthropicVertex(region="region", project_id="project", credentials=_credentials_to_refresh(url))
        with pytest.raises(RefreshError, match="invalid_grant"):
            await client.messages.create(
                max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
            )

    assert paths == ["/token"]


class TestAsyncAnthropicVertex:
    client = AsyncAnthropicVertex(region="region", project_id="project", access_token="my-access-token")

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    async def test_client_user_profile_id_is_kept(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__startswith=MODELS_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(default_headers={"anthropic-user-profile-id": "uprof_client"})

        await client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert calls[0].request.headers["anthropic-user-profile-id"] == "uprof_client"

    def test_copy_x_stainless_helper_header_appends(self) -> None:
        # `x-stainless-helper` accumulates across copies instead of being clobbered
        client = AsyncAnthropicVertex(
            base_url=base_url,
            region="region",
            project_id="project",
            _strict_response_validation=True,
            default_headers={"x-stainless-helper": "parent"},
        )
        copied = client.copy(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers["x-stainless-helper"] == "parent, child"

    @pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
    @pytest.mark.respx()
    @pytest.mark.asyncio()
    async def test_beta_tool_runner_routes_through_raw_predict(self, respx_mock: MockRouter) -> None:
        @beta_async_tool
        async def get_weather(city: str) -> str:
            """Get the weather.

            Args:
                city: city name
            """
            return f"sunny in {city}"

        respx_mock.post(url__startswith="https://region-aiplatform.googleapis.com/").mock(
            side_effect=_tool_runner_responses()
        )

        final = await self.client.beta.messages.tool_runner(
            model="claude-haiku-4-5@20251001",
            max_tokens=256,
            messages=[{"role": "user", "content": "weather in Paris?"}],
            tools=[get_weather],
        ).until_done()

        assert final.stop_reason == "end_turn"
        _assert_tool_runner_calls(cast("list[MockRequestCall]", respx_mock.calls))

    def test_beta_messages_helpers_are_bound(self) -> None:
        for name in ("create", "parse", "stream", "tool_runner", "count_tokens"):
            assert callable(getattr(self.client.beta.messages, name))


def _adc_stub(calls: list[str | None], *, default_project_id: str = "adc-project-123", token: str = "adc-token") -> Any:
    def _load_auth(*, project_id: str | None) -> tuple[Any, str]:
        calls.append(project_id)
        return Credentials(token=token), default_project_id if project_id is None else project_id

    return _load_auth


def test_sync_resolves_project_id_from_adc_on_messages_create(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return _vertex_message([{"type": "text", "text": "hello"}], "end_turn")

    client = AnthropicVertex(
        region="us-east5",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    for _ in range(2):
        msg = client.messages.create(
            max_tokens=16,
            model="claude-haiku-4-5@20251001",
            messages=[{"role": "user", "content": "hi"}],
        )
        assert msg.stop_reason == "end_turn"

    assert client.project_id == "adc-project-123"
    assert load_calls == [None]
    assert len(seen) == 2
    for req in seen:
        assert (
            str(req.url)
            == "https://us-east5-aiplatform.googleapis.com/v1/projects/adc-project-123/locations/us-east5/publishers/anthropic/models/claude-haiku-4-5@20251001:rawPredict"
        )
        assert req.headers["Authorization"] == "Bearer adc-token"


def test_sync_resolves_project_id_from_adc_on_count_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"input_tokens": 42})

    client = AnthropicVertex(
        region="us-east5",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    result = client.messages.count_tokens(
        model="claude-haiku-4-5@20251001",
        messages=[{"role": "user", "content": "hi"}],
    )

    assert result.input_tokens == 42
    assert client.project_id == "adc-project-123"
    assert load_calls == [None]
    assert len(seen) == 1
    assert (
        str(seen[0].url)
        == "https://us-east5-aiplatform.googleapis.com/v1/projects/adc-project-123/locations/us-east5/publishers/anthropic/models/count-tokens:rawPredict"
    )
    assert seen[0].headers["Authorization"] == "Bearer adc-token"


@pytest.mark.asyncio()
async def test_async_resolves_project_id_from_adc_on_messages_create(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return _vertex_message([{"type": "text", "text": "hello"}], "end_turn")

    client = AsyncAnthropicVertex(
        region="us-east5",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    for _ in range(2):
        msg = await client.messages.create(
            max_tokens=16,
            model="claude-haiku-4-5@20251001",
            messages=[{"role": "user", "content": "hi"}],
        )
        assert msg.stop_reason == "end_turn"

    assert client.project_id == "adc-project-123"
    assert load_calls == [None]
    assert len(seen) == 2
    for req in seen:
        assert (
            str(req.url)
            == "https://us-east5-aiplatform.googleapis.com/v1/projects/adc-project-123/locations/us-east5/publishers/anthropic/models/claude-haiku-4-5@20251001:rawPredict"
        )
        assert req.headers["Authorization"] == "Bearer adc-token"


@pytest.mark.asyncio()
async def test_async_resolves_project_id_from_adc_on_count_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"input_tokens": 42})

    client = AsyncAnthropicVertex(
        region="us-east5",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    result = await client.messages.count_tokens(
        model="claude-haiku-4-5@20251001",
        messages=[{"role": "user", "content": "hi"}],
    )

    assert result.input_tokens == 42
    assert client.project_id == "adc-project-123"
    assert load_calls == [None]
    assert len(seen) == 1
    assert (
        str(seen[0].url)
        == "https://us-east5-aiplatform.googleapis.com/v1/projects/adc-project-123/locations/us-east5/publishers/anthropic/models/count-tokens:rawPredict"
    )
    assert seen[0].headers["Authorization"] == "Bearer adc-token"


def test_sync_access_token_without_project_id_does_not_load_adc(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    client = AnthropicVertex(region="us-east5", access_token="manual-token")
    with pytest.raises(RuntimeError, match="No project_id was given"):
        client.messages.create(
            max_tokens=16,
            model="claude-haiku-4-5@20251001",
            messages=[{"role": "user", "content": "hi"}],
        )

    assert load_calls == []


def test_sync_resolves_project_id_from_adc_with_custom_authorization_header(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_VERTEX_PROJECT_ID", raising=False)
    load_calls: list[str | None] = []
    monkeypatch.setattr("anthropic._cloud_clients.vertex._client.load_auth", _adc_stub(load_calls))

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return _vertex_message([{"type": "text", "text": "hello"}], "end_turn")

    client = AnthropicVertex(
        region="us-east5",
        default_headers={"Authorization": "Bearer caller-token"},
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    client.messages.create(
        max_tokens=16,
        model="claude-haiku-4-5@20251001",
        messages=[{"role": "user", "content": "hi"}],
    )

    assert client.project_id == "adc-project-123"
    assert load_calls == [None]
    assert seen[0].headers["Authorization"] == "Bearer caller-token"

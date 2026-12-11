from __future__ import annotations

import os
import sys
import json
from typing import Any, Dict, List, cast
from collections.abc import Iterator
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter
from google.auth.exceptions import RefreshError, TransportError
from google.oauth2.credentials import Credentials

from anthropic import (
    APIStatusError,
    AnthropicVertex,
    BadRequestError,
    OverloadedError,
    CredentialsError,
    APIConnectionError,
    InternalServerError,
    AsyncAnthropicVertex,
    PreconditionFailedError,
    beta_tool,
    beta_async_tool,
)
from anthropic.types import ToolNameConflictError
from anthropic._compat import PYDANTIC_V1
from anthropic._constants import ANTHROPIC_API_VERSION
from anthropic._base_client import BaseClient
from anthropic.lib.vertex._auth import refresh_auth
from anthropic.lib._extras._common import MissingDependencyError

from .utils import LOST_CONNECTION_ANSWERS, low_retry_timeout, server_that_answers

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class MockRequestCall(Protocol):
    request: httpx2.Request


MODELS_URL = (
    "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/"
)
TOOL_RUNNER_URL = "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-haiku-4-5@20251001:rawPredict"

PROJECT_ID_AND_REGION_PATHS = [
    ("my-project", "us-east5", "/v1/projects/my-project/locations/us-east5"),
    ("example.com:my-project", "global", "/v1/projects/example.com:my-project/locations/global"),
    ("pro/ject", "region", "/v1/projects/pro%2Fject/locations/region"),
    ("project", "reg/ion", "/v1/projects/project/locations/reg%2Fion"),
    ("a/../b?c#d", "region", "/v1/projects/a%2F..%2Fb%3Fc%23d/locations/region"),
    ("a;b", "region", "/v1/projects/a;b/locations/region"),
    ("project", "a;b", "/v1/projects/project/locations/a;b"),
]
DOT_SEGMENT_PROJECT_IDS_AND_REGIONS = [(".", "region"), ("..", "region"), ("project", "."), ("project", "..")]
# Some servers drop `;` and the rest of its segment, which would leave these empty, `.` or `..`.
REFUSED_BEFORE_SEMICOLON_PROJECT_IDS_AND_REGIONS = [
    (";x", "region", "starting with ';'"),
    (".;x", "region", "dot-segment"),
    ("..;x", "region", "dot-segment"),
    ("project", ";x", "starting with ';'"),
    ("project", ".;x", "dot-segment"),
    ("project", "..;x", "dot-segment"),
]
MODEL_PATH_SEGMENTS = [
    ("a;b", "a%3Bb"),
    ("a;b;c", "a%3Bb%3Bc"),
    ("...;x", "...%3Bx"),
    ("..x;y", "..x%3By"),
    ("x;..", "x%3B.."),
    ("m:otherVerb;x", "m:otherVerb%3Bx"),
    ("a%3Bb", "a%253Bb"),
    ("..", ".."),
    (".", "."),
    ("../../x", "..%2F..%2Fx"),
    ("claude-sonnet-4-5@20250929", "claude-sonnet-4-5@20250929"),
]
REFUSED_BEFORE_SEMICOLON_MODELS = [
    (";", "starting with ';'"),
    (";x", "starting with ';'"),
    (".;x", "dot-segment"),
    ("..;", "dot-segment"),
    ("..;x", "dot-segment"),
]

STATUS_ERRORS = [
    pytest.param(
        400,
        {
            "type": "invalid_request_error",
            "message": "Tool name is already in use",
            "details": {"error_code": "tool_name_conflict"},
        },
        ToolNameConflictError,
        BadRequestError,
        id="error-code",
    ),
    pytest.param(
        412,
        {"type": "invalid_request_error", "message": "Precondition failed"},
        PreconditionFailedError,
        APIStatusError,
        id="status",
    ),
    pytest.param(
        529,
        {"type": "overloaded_error", "message": "Overloaded"},
        OverloadedError,
        InternalServerError,
        id="narrowed-status",
    ),
]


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


@pytest.fixture
def tokenless_credentials(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    class TokenlessCredentials:
        token = None
        expired = False

    credentials = TokenlessCredentials()
    refreshed: list[object] = []

    def refresh_without_token(value: object) -> None:
        refreshed.append(value)

    monkeypatch.setattr("anthropic.lib.vertex._client.refresh_auth", refresh_without_token)
    yield credentials
    assert refreshed == [credentials]


class TestAnthropicVertex:
    client = AnthropicVertex(region="region", project_id="project", access_token="my-access-token")

    @pytest.mark.respx()
    @pytest.mark.parametrize("beta", [False, True])
    def test_tokenless_credentials_after_refresh(
        self, tokenless_credentials: object, respx_mock: MockRouter, beta: bool
    ) -> None:
        with AnthropicVertex(
            region="region", project_id="project", credentials=cast(Any, tokenless_credentials)
        ) as client:
            messages = client.beta.messages if beta else client.messages
            with pytest.raises(CredentialsError) as exc_info:
                messages.create(
                    model="claude-3-sonnet@20240229",
                    max_tokens=16,
                    messages=[{"role": "user", "content": "Hello"}],
                )

        assert str(exc_info.value) == "Could not resolve API token from the environment"
        assert not respx_mock.calls

    @pytest.mark.respx()
    def test_messages_retries(self, respx_mock: MockRouter) -> None:
        request_url = "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-3-sonnet@20240229:rawPredict"
        respx_mock.post(request_url).mock(
            side_effect=[
                httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
                httpx2.Response(200, json={"foo": "bar"}),
            ]
        )

        self.client.messages.create(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-sonnet@20240229",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)

        assert len(calls) == 2

        assert calls[0].request.url == request_url
        assert calls[1].request.url == request_url

    @pytest.mark.respx()
    @pytest.mark.parametrize(("status", "error", "error_class", "parent_class"), STATUS_ERRORS)
    def test_status_error_class(
        self,
        status: int,
        error: dict[str, object],
        error_class: type[APIStatusError],
        parent_class: type[APIStatusError],
        respx_mock: MockRouter,
    ) -> None:
        respx_mock.post(TOOL_RUNNER_URL).mock(
            return_value=httpx2.Response(status, json={"type": "error", "error": error})
        )

        with pytest.raises(parent_class) as exc_info:
            self.client.with_options(max_retries=0).messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-haiku-4-5@20251001",
            )

        assert type(exc_info.value) is error_class

    @pytest.mark.respx()
    def test_extra_body_anthropic_version_wins(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOOL_RUNNER_URL).mock(return_value=_vertex_message([], "end_turn"))

        self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude-haiku-4-5@20251001",
            extra_body={"anthropic_version": "vertex-2023-10-16"},
        )

        request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert json.loads(request.content)["anthropic_version"] == "vertex-2023-10-16"

    @pytest.mark.respx()
    def test_user_profile_id_is_sent_in_the_header(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__startswith=MODELS_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )
        self.client.beta.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )
        self.client.messages.count_tokens(
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert len(calls) == 3
        for call in calls:
            assert call.request.headers["anthropic-user-profile-id"] == "uprof_test"
            assert "user_profile_id" not in json.loads(call.request.content)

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

    def test_user_profiles_not_available(self) -> None:
        assert not hasattr(self.client, "user_profiles")
        assert not hasattr(self.client.beta, "user_profiles")

    def test_copy(self) -> None:
        copied = self.client.copy()
        assert id(copied) != id(self.client)

        copied = self.client.copy(region="another-region", project_id="another-project")
        assert copied.region == "another-region"
        assert self.client.region == "region"
        assert copied.project_id == "another-project"
        assert self.client.project_id == "project"

    def test_with_options(self) -> None:
        copied = self.client.with_options(region="another-region", project_id="another-project")
        assert copied.region == "another-region"
        assert self.client.region == "region"
        assert copied.project_id == "another-project"
        assert self.client.project_id == "project"

    def test_copy_default_options(self) -> None:
        # options that have a default are overridden correctly
        copied = self.client.copy(max_retries=7)
        assert copied.max_retries == 7
        assert self.client.max_retries == 2

        copied2 = copied.copy(max_retries=6)
        assert copied2.max_retries == 6
        assert copied.max_retries == 7

        # timeout
        assert isinstance(self.client.timeout, httpx2.Timeout)
        copied = self.client.copy(timeout=None)
        assert copied.timeout is None
        assert isinstance(self.client.timeout, httpx2.Timeout)

    def test_copy_default_headers(self) -> None:
        client = AnthropicVertex(
            base_url=base_url,
            region="region",
            project_id="project",
            _strict_response_validation=True,
            default_headers={"X-Foo": "bar"},
        )
        assert client.default_headers["X-Foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert copied.default_headers["X-Foo"] == "bar"

        # merges already given headers
        copied = client.copy(default_headers={"X-Bar": "stainless"})
        assert copied.default_headers["X-Foo"] == "bar"
        assert copied.default_headers["X-Bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_headers={"X-Foo": "stainless"})
        assert copied.default_headers["X-Foo"] == "stainless"

        # set_default_headers

        # completely overrides already set values
        copied = client.copy(set_default_headers={})
        assert copied.default_headers.get("X-Foo") is None

        copied = client.copy(set_default_headers={"X-Bar": "Robert"})
        assert copied.default_headers["X-Bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_headers` and `set_default_headers` arguments are mutually exclusive",
        ):
            client.copy(set_default_headers={}, default_headers={"X-Foo": "Bar"})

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

    def test_global_region_base_url(self) -> None:
        """Test that global region uses the correct base URL."""
        client = AnthropicVertex(region="global", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.googleapis.com/v1"

    def test_us_region_base_url(self) -> None:
        """Test that us region uses the correct base URL."""
        client = AnthropicVertex(region="us", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.us.rep.googleapis.com/v1"

    def test_eu_region_base_url(self) -> None:
        """Test that us region uses the correct base URL."""
        client = AnthropicVertex(region="eu", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.eu.rep.googleapis.com/v1"

    @pytest.mark.parametrize("region", ["us-central1", "europe-west1", "asia-southeast1"])
    def test_regional_base_url(self, region: str) -> None:
        """Test that regional endpoints use the correct base URL format."""
        client = AnthropicVertex(region=region, project_id="test-project", access_token="fake-token")
        expected_url = f"https://{region}-aiplatform.googleapis.com/v1"
        assert str(client.base_url).rstrip("/") == expected_url

    def test_env_var_base_url_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ANTHROPIC_VERTEX_BASE_URL environment variable does not override client arg."""
        test_url = "https://custom-endpoint.googleapis.com/v1"

        monkeypatch.setenv("ANTHROPIC_VERTEX_BASE_URL", test_url)

        client = AnthropicVertex(
            region="global",  # we expect this to get ignored since the user is providing a base_url
            project_id="test-project",
            access_token="fake-token",
            base_url="https://test.googleapis.com/v1",
        )
        assert str(client.base_url).rstrip("/") == "https://test.googleapis.com/v1"

    @pytest.mark.respx()
    def test_model_is_percent_encoded_in_path(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="we:ird/model?x=1#frag ment",
        )
        self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-7-sonnet@20250219",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert len(calls) == 2
        assert (
            calls[0].request.url
            == "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/we:ird%2Fmodel%3Fx=1%23frag%20ment:rawPredict"
        )
        assert (
            calls[1].request.url
            == "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-3-7-sonnet@20250219:rawPredict"
        )

    @pytest.mark.respx()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region", "prefix"), PROJECT_ID_AND_REGION_PATHS)
    def test_project_id_and_region_are_percent_encoded_in_path(
        self, project_id: str, region: str, prefix: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id=project_id, region=region, base_url=self.client.base_url)
        messages = client.beta.messages if beta else client.messages

        messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-4-5@20250929",
        )
        messages.count_tokens(
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-4-5@20250929",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"{prefix}/publishers/anthropic/models/claude-sonnet-4-5@20250929:rawPredict",
            f"{prefix}/publishers/anthropic/models/count-tokens:rawPredict",
        ]

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region"), DOT_SEGMENT_PROJECT_IDS_AND_REGIONS)
    def test_dot_segment_project_id_or_region_is_rejected(
        self, project_id: str, region: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id=project_id, region=region)
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match="dot-segment"):
            messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )
        with pytest.raises(ValueError, match="dot-segment"):
            messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region", "message"), REFUSED_BEFORE_SEMICOLON_PROJECT_IDS_AND_REGIONS)
    def test_empty_or_dot_segment_before_semicolon_in_project_id_or_region_is_rejected(
        self, project_id: str, region: str, message: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = AnthropicVertex(region=region, project_id=project_id, access_token="my-access-token")
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match=message):
            messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )
        with pytest.raises(ValueError, match=message):
            messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize(("model", "segment"), MODEL_PATH_SEGMENTS)
    def test_semicolon_in_model_is_percent_encoded_in_path(
        self, model: str, segment: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"/v1/projects/project/locations/region/publishers/anthropic/models/{segment}:{'streamRawPredict' if stream else 'rawPredict'}"
        ]

    @pytest.mark.respx()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    def test_semicolon_in_project_id_and_region_is_kept_beside_one_in_model(
        self, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id="a;b", region="c;d")
        messages = client.beta.messages if beta else client.messages

        messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model="e;f", stream=stream
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"/v1/projects/a;b/locations/c;d/publishers/anthropic/models/e%3Bf:{'streamRawPredict' if stream else 'rawPredict'}"
        ]

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize(("model", "message"), REFUSED_BEFORE_SEMICOLON_MODELS)
    def test_empty_or_dot_segment_before_semicolon_in_model_is_rejected(
        self, model: str, message: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        with pytest.raises(ValueError, match=message):
            messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    def test_empty_model_is_rejected(self, stream: bool, beta: bool, respx_mock: MockRouter) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        with pytest.raises(ValueError, match="Expected a non-empty value for `model` but received ''"):
            messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model="", stream=stream
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize("name", ["project_id", "region"])
    def test_empty_project_id_or_region_is_rejected_on_request(
        self, name: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.copy()
        setattr(client, name, "")
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match=f"Expected a non-empty value for `{name}` but received ''"):
            messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
                stream=stream,
            )
        with pytest.raises(ValueError, match=f"Expected a non-empty value for `{name}` but received ''"):
            messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    def test_empty_project_id_argument_is_rejected(self, respx_mock: MockRouter) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = AnthropicVertex(region="region", project_id="", access_token="my-access-token")

        with pytest.raises(ValueError, match="Expected a non-empty value for `project_id` but received ''"):
            client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.parametrize(
        "base_url", [None, "https://example.test/v1"], ids=["derived-base-url", "explicit-base-url"]
    )
    @pytest.mark.parametrize("from_env", [False, True], ids=["argument", "environment"])
    def test_empty_region_is_rejected_at_construction(
        self, from_env: bool, base_url: str | None, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with pytest.raises(ValueError, match="Expected a non-empty value for `region` but received ''"):
            if from_env:
                monkeypatch.setenv("CLOUD_ML_REGION", "")
                AnthropicVertex(project_id="project", access_token="my-access-token", base_url=base_url)
            else:
                AnthropicVertex(region="", project_id="project", access_token="my-access-token", base_url=base_url)

    @pytest.mark.respx(assert_all_called=False)
    def test_empty_project_id_environment_variable_is_unset(
        self, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        monkeypatch.setenv("ANTHROPIC_VERTEX_PROJECT_ID", "")
        client = AnthropicVertex(region="region", access_token="my-access-token")

        with pytest.raises(RuntimeError, match="No project_id was given"):
            client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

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


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_copy_with_new_region_sends_to_that_region(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(path__regex=":rawPredict$").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    if sync:
        client = AnthropicVertex(region="us-central1", project_id="project", access_token="token")
        client.copy(region="europe-west1").messages.create(max_tokens=16, messages=[], model="model")
    else:
        aclient = AsyncAnthropicVertex(region="us-central1", project_id="project", access_token="token")
        await aclient.copy(region="europe-west1").messages.create(max_tokens=16, messages=[], model="model")

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url.host == "europe-west1-aiplatform.googleapis.com"
    assert "/locations/europe-west1/" in request.url.path


@pytest.mark.parametrize("client_class", [AnthropicVertex, AsyncAnthropicVertex])
def test_copy_with_new_region_keeps_supplied_base_url(
    client_class: type[AnthropicVertex] | type[AsyncAnthropicVertex], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = client_class(
        region="us-central1", project_id="project", access_token="token", base_url="https://example.com"
    )
    assert client.copy(region="europe-west1").base_url == "https://example.com"

    client = client_class(region="us-central1", project_id="project", access_token="token")
    client.base_url = "https://example.com"
    assert client.copy(region="europe-west1").base_url == "https://example.com"

    monkeypatch.setenv("ANTHROPIC_VERTEX_BASE_URL", "https://example.com")
    client = client_class(region="us-central1", project_id="project", access_token="token")
    monkeypatch.delenv("ANTHROPIC_VERTEX_BASE_URL")
    assert client.copy(region="europe-west1").base_url == "https://example.com"


def test_refresh_without_google_auth_raises_actionable_error(monkeypatch: pytest.MonkeyPatch) -> None:
    # `None` in sys.modules makes the import fail even when google-auth is installed.
    monkeypatch.setitem(sys.modules, "google.auth.transport.requests", cast(Any, None))

    class FakeCredentials:
        def refresh(self, _request: object) -> None:
            raise AssertionError("should not be reached: building the request needs google-auth")

    with pytest.raises(MissingDependencyError, match=r"anthropic\[vertex\]"):
        refresh_auth(cast(Any, FakeCredentials()))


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


def test_token_connection_error_leaves_out_url_that_its_cause_quotes() -> None:
    credentials = _credentials_to_refresh("ftp://user:pw-dummy@127.0.0.1")
    client = AnthropicVertex(region="region", project_id="project", credentials=credentials, max_retries=0)
    with pytest.raises(APIConnectionError) as exc_info:
        client.messages.create(
            max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
        )

    assert "pw-dummy" in str(exc_info.value.__cause__)
    assert str(exc_info.value) == "Could not reach 127.0.0.1 for an access token"


def test_token_url_that_cannot_be_parsed_keeps_its_error() -> None:
    credentials = _credentials_to_refresh("https://user:pw?dummy@gw.invalid")
    client = AnthropicVertex(region="region", project_id="project", credentials=credentials)
    with pytest.raises(TransportError):
        client.messages.create(
            max_tokens=1, model="claude-haiku-4-5@20251001", messages=[{"role": "user", "content": "hi"}]
        )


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
    @pytest.mark.parametrize("beta", [False, True])
    async def test_tokenless_credentials_after_refresh(
        self, tokenless_credentials: object, respx_mock: MockRouter, beta: bool
    ) -> None:
        async with AsyncAnthropicVertex(
            region="region", project_id="project", credentials=cast(Any, tokenless_credentials)
        ) as client:
            messages = client.beta.messages if beta else client.messages
            with pytest.raises(CredentialsError) as exc_info:
                await messages.create(
                    model="claude-3-sonnet@20240229",
                    max_tokens=16,
                    messages=[{"role": "user", "content": "Hello"}],
                )

        assert str(exc_info.value) == "Could not resolve API token from the environment"
        assert not respx_mock.calls

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    async def test_messages_retries(self, respx_mock: MockRouter) -> None:
        request_url = "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-3-sonnet@20240229:rawPredict"
        respx_mock.post(request_url).mock(
            side_effect=[
                httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
                httpx2.Response(200, json={"foo": "bar"}),
            ]
        )

        await self.client.with_options(timeout=0.2).messages.create(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": "Say hello there!",
                }
            ],
            model="claude-3-sonnet@20240229",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)

        assert len(calls) == 2

        assert calls[0].request.url == request_url
        assert calls[1].request.url == request_url

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    @pytest.mark.parametrize(("status", "error", "error_class", "parent_class"), STATUS_ERRORS)
    async def test_status_error_class(
        self,
        status: int,
        error: dict[str, object],
        error_class: type[APIStatusError],
        parent_class: type[APIStatusError],
        respx_mock: MockRouter,
    ) -> None:
        respx_mock.post(TOOL_RUNNER_URL).mock(
            return_value=httpx2.Response(status, json={"type": "error", "error": error})
        )

        with pytest.raises(parent_class) as exc_info:
            await self.client.with_options(max_retries=0).messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-haiku-4-5@20251001",
            )

        assert type(exc_info.value) is error_class

    @pytest.mark.respx()
    async def test_extra_body_anthropic_version_wins(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOOL_RUNNER_URL).mock(return_value=_vertex_message([], "end_turn"))

        await self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude-haiku-4-5@20251001",
            extra_body={"anthropic_version": "vertex-2023-10-16"},
        )

        request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert json.loads(request.content)["anthropic_version"] == "vertex-2023-10-16"

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    async def test_user_profile_id_is_sent_in_the_header(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__startswith=MODELS_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        await self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )
        await self.client.beta.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )
        await self.client.messages.count_tokens(
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-sonnet@20240229",
            user_profile_id="uprof_test",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert len(calls) == 3
        for call in calls:
            assert call.request.headers["anthropic-user-profile-id"] == "uprof_test"
            assert "user_profile_id" not in json.loads(call.request.content)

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

    def test_user_profiles_not_available(self) -> None:
        assert not hasattr(self.client, "user_profiles")
        assert not hasattr(self.client.beta, "user_profiles")

    def test_copy(self) -> None:
        copied = self.client.copy()
        assert id(copied) != id(self.client)

        copied = self.client.copy(region="another-region", project_id="another-project")
        assert copied.region == "another-region"
        assert self.client.region == "region"
        assert copied.project_id == "another-project"
        assert self.client.project_id == "project"

    def test_with_options(self) -> None:
        copied = self.client.with_options(region="another-region", project_id="another-project")
        assert copied.region == "another-region"
        assert self.client.region == "region"
        assert copied.project_id == "another-project"
        assert self.client.project_id == "project"

    def test_copy_default_options(self) -> None:
        # options that have a default are overridden correctly
        copied = self.client.copy(max_retries=7)
        assert copied.max_retries == 7
        assert self.client.max_retries == 2

        copied2 = copied.copy(max_retries=6)
        assert copied2.max_retries == 6
        assert copied.max_retries == 7

        # timeout
        assert isinstance(self.client.timeout, httpx2.Timeout)
        copied = self.client.copy(timeout=None)
        assert copied.timeout is None
        assert isinstance(self.client.timeout, httpx2.Timeout)

    def test_copy_default_headers(self) -> None:
        client = AsyncAnthropicVertex(
            base_url=base_url,
            region="region",
            project_id="project",
            _strict_response_validation=True,
            default_headers={"X-Foo": "bar"},
        )
        assert client.default_headers["X-Foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert copied.default_headers["X-Foo"] == "bar"

        # merges already given headers
        copied = client.copy(default_headers={"X-Bar": "stainless"})
        assert copied.default_headers["X-Foo"] == "bar"
        assert copied.default_headers["X-Bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_headers={"X-Foo": "stainless"})
        assert copied.default_headers["X-Foo"] == "stainless"

        # set_default_headers

        # completely overrides already set values
        copied = client.copy(set_default_headers={})
        assert copied.default_headers.get("X-Foo") is None

        copied = client.copy(set_default_headers={"X-Bar": "Robert"})
        assert copied.default_headers["X-Bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_headers` and `set_default_headers` arguments are mutually exclusive",
        ):
            client.copy(set_default_headers={}, default_headers={"X-Foo": "Bar"})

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

    def test_global_region_base_url(self) -> None:
        """Test that global region uses the correct base URL."""
        client = AsyncAnthropicVertex(region="global", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.googleapis.com/v1"

    def test_us_region_base_url(self) -> None:
        """Test that us region uses the correct base URL."""
        client = AsyncAnthropicVertex(region="us", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.us.rep.googleapis.com/v1"

    def test_eu_region_base_url(self) -> None:
        """Test that eu region uses the correct base URL."""
        client = AsyncAnthropicVertex(region="eu", project_id="test-project", access_token="fake-token")
        assert str(client.base_url).rstrip("/") == "https://aiplatform.eu.rep.googleapis.com/v1"

    def test_regional_base_url(self) -> None:
        """Test that regional endpoints use the correct base URL format."""
        test_regions = ["us-central1", "europe-west1", "asia-southeast1"]

        for region in test_regions:
            client = AsyncAnthropicVertex(region=region, project_id="test-project", access_token="fake-token")
            expected_url = f"https://{region}-aiplatform.googleapis.com/v1"
            assert str(client.base_url).rstrip("/") == expected_url

    def test_env_var_base_url_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ANTHROPIC_VERTEX_BASE_URL environment variable does not override client arg."""
        test_url = "https://custom-endpoint.googleapis.com/v1"

        monkeypatch.setenv("ANTHROPIC_VERTEX_BASE_URL", test_url)

        client = AsyncAnthropicVertex(
            region="global",  # we expect this to get ignored since the user is providing a base_url
            project_id="test-project",
            access_token="fake-token",
            base_url="https://test.googleapis.com/v1",
        )
        assert str(client.base_url).rstrip("/") == "https://test.googleapis.com/v1"

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    async def test_model_is_percent_encoded_in_path(self, respx_mock: MockRouter) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        await self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="we:ird/model?x=1#frag ment",
        )
        await self.client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-3-7-sonnet@20250219",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert len(calls) == 2
        assert (
            calls[0].request.url
            == "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/we:ird%2Fmodel%3Fx=1%23frag%20ment:rawPredict"
        )
        assert (
            calls[1].request.url
            == "https://region-aiplatform.googleapis.com/v1/projects/project/locations/region/publishers/anthropic/models/claude-3-7-sonnet@20250219:rawPredict"
        )

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region", "prefix"), PROJECT_ID_AND_REGION_PATHS)
    async def test_project_id_and_region_are_percent_encoded_in_path(
        self, project_id: str, region: str, prefix: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id=project_id, region=region, base_url=self.client.base_url)
        messages = client.beta.messages if beta else client.messages

        await messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-4-5@20250929",
        )
        await messages.count_tokens(
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="claude-sonnet-4-5@20250929",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"{prefix}/publishers/anthropic/models/claude-sonnet-4-5@20250929:rawPredict",
            f"{prefix}/publishers/anthropic/models/count-tokens:rawPredict",
        ]

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region"), DOT_SEGMENT_PROJECT_IDS_AND_REGIONS)
    async def test_dot_segment_project_id_or_region_is_rejected(
        self, project_id: str, region: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id=project_id, region=region)
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match="dot-segment"):
            await messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )
        with pytest.raises(ValueError, match="dot-segment"):
            await messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize(("project_id", "region", "message"), REFUSED_BEFORE_SEMICOLON_PROJECT_IDS_AND_REGIONS)
    async def test_empty_or_dot_segment_before_semicolon_in_project_id_or_region_is_rejected(
        self, project_id: str, region: str, message: str, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = AsyncAnthropicVertex(region=region, project_id=project_id, access_token="my-access-token")
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match=message):
            await messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )
        with pytest.raises(ValueError, match=message):
            await messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize(("model", "segment"), MODEL_PATH_SEGMENTS)
    async def test_semicolon_in_model_is_percent_encoded_in_path(
        self, model: str, segment: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        await messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"/v1/projects/project/locations/region/publishers/anthropic/models/{segment}:{'streamRawPredict' if stream else 'rawPredict'}"
        ]

    @pytest.mark.respx()
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    async def test_semicolon_in_project_id_and_region_is_kept_beside_one_in_model(
        self, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.with_options(project_id="a;b", region="c;d")
        messages = client.beta.messages if beta else client.messages

        await messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model="e;f", stream=stream
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert [call.request.url.raw_path.decode() for call in calls] == [
            f"/v1/projects/a;b/locations/c;d/publishers/anthropic/models/e%3Bf:{'streamRawPredict' if stream else 'rawPredict'}"
        ]

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize(("model", "message"), REFUSED_BEFORE_SEMICOLON_MODELS)
    async def test_empty_or_dot_segment_before_semicolon_in_model_is_rejected(
        self, model: str, message: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        with pytest.raises(ValueError, match=message):
            await messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    async def test_empty_model_is_rejected(self, stream: bool, beta: bool, respx_mock: MockRouter) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        messages = self.client.beta.messages if beta else self.client.messages

        with pytest.raises(ValueError, match="Expected a non-empty value for `model` but received ''"):
            await messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model="", stream=stream
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    @pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
    @pytest.mark.parametrize("stream", [False, True], ids=["rawPredict", "streamRawPredict"])
    @pytest.mark.parametrize("name", ["project_id", "region"])
    async def test_empty_project_id_or_region_is_rejected_on_request(
        self, name: str, stream: bool, beta: bool, respx_mock: MockRouter
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = self.client.copy()
        setattr(client, name, "")
        messages = client.beta.messages if beta else client.messages

        with pytest.raises(ValueError, match=f"Expected a non-empty value for `{name}` but received ''"):
            await messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
                stream=stream,
            )
        with pytest.raises(ValueError, match=f"Expected a non-empty value for `{name}` but received ''"):
            await messages.count_tokens(
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    async def test_empty_project_id_argument_is_rejected(self, respx_mock: MockRouter) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = AsyncAnthropicVertex(region="region", project_id="", access_token="my-access-token")

        with pytest.raises(ValueError, match="Expected a non-empty value for `project_id` but received ''"):
            await client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

    @pytest.mark.parametrize(
        "base_url", [None, "https://example.test/v1"], ids=["derived-base-url", "explicit-base-url"]
    )
    @pytest.mark.parametrize("from_env", [False, True], ids=["argument", "environment"])
    def test_empty_region_is_rejected_at_construction(
        self, from_env: bool, base_url: str | None, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with pytest.raises(ValueError, match="Expected a non-empty value for `region` but received ''"):
            if from_env:
                monkeypatch.setenv("CLOUD_ML_REGION", "")
                AsyncAnthropicVertex(project_id="project", access_token="my-access-token", base_url=base_url)
            else:
                AsyncAnthropicVertex(region="", project_id="project", access_token="my-access-token", base_url=base_url)

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.asyncio()
    async def test_empty_project_id_environment_variable_is_unset(
        self, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        route = respx_mock.post(url__regex=r".*").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        monkeypatch.setenv("ANTHROPIC_VERTEX_PROJECT_ID", "")
        client = AsyncAnthropicVertex(region="region", access_token="my-access-token")

        with pytest.raises(RuntimeError, match="No project_id was given"):
            await client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="claude-sonnet-4-5@20250929",
            )

        assert route.call_count == 0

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

import re
import json
import base64
import struct
import typing as t
import binascii
import tempfile
import threading
from typing import TypedDict, cast
from typing_extensions import Protocol

import httpx2
import pytest
import time_machine
from respx import MockRouter
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import Credentials

from anthropic import (
    CallNext,
    APIRequest,
    APIResponse,
    AsyncCallNext,
    APIStatusError,
    BadRequestError,
    OverloadedError,
    AnthropicBedrock,
    AsyncAPIResponse,
    CredentialsError,
    InternalServerError,
    AsyncAnthropicBedrock,
    PreconditionFailedError,
    beta_tool,
    not_given,
    beta_async_tool,
)
from anthropic.types import MessageTokensCount, ToolNameConflictError
from anthropic._compat import PYDANTIC_V1
from anthropic._models import FinalRequestOptions
from anthropic._constants import ANTHROPIC_API_VERSION
from anthropic.types.beta import BetaMessageTokensCount, BetaManagedAgentsAWSRoleExecutionIdentityParams
from anthropic._exceptions import AnthropicError
from anthropic._base_client import make_request_options
from anthropic._cloud_clients.bedrock._client import _prepare_options
from anthropic._cloud_clients.bedrock._stream_decoder import _chunk_bytes_to_sse

sync_client = AnthropicBedrock(
    aws_region="us-east-1",
    aws_access_key="example-access-key",
    aws_secret_key="example-secret-key",
)
async_client = AsyncAnthropicBedrock(
    aws_region="us-east-1",
    aws_access_key="example-access-key",
    aws_secret_key="example-secret-key",
)


INVOKE_URL = re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")

DOT_SEGMENT_MODELS = [".", "..", "..;x", ".;x", "..;", ".;a=b", "..;x;y"]
EMPTY_MODELS = ["", ";", ";x", ";a=b", ";.."]
SEMICOLON_MODEL_SEGMENTS = [
    ("a;b", b"a;b"),
    ("...;x", b"...;x"),
    ("..x;y", b"..x;y"),
    ("x;..", b"x;.."),
    ("a;b/c d", b"a;b%2Fc%20d"),
    ("..%3Bx", b"..%253Bx"),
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


class MockRequestCall(Protocol):
    request: httpx2.Request


class AwsConfigProfile(TypedDict):
    # Available regions: https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions.html#available-regions
    name: t.Union[t.Literal["default"], str]
    region: str


def profile_to_ini(profile: AwsConfigProfile) -> str:
    """
    Convert an AWS config profile to an INI format string.
    """

    profile_name = profile["name"] if profile["name"] == "default" else f"profile {profile['name']}"
    return f"[{profile_name}]\nregion = {profile['region']}\n"


@pytest.fixture
def profiles() -> t.List[AwsConfigProfile]:
    return [
        {"name": "default", "region": "us-east-2"},
    ]


@pytest.fixture
def mock_aws_config(
    profiles: t.List[AwsConfigProfile],
    monkeypatch: t.Any,
) -> t.Iterable[None]:
    with tempfile.NamedTemporaryFile(mode="w+", delete=True) as temp_file:
        for profile in profiles:
            temp_file.write(profile_to_ini(profile))
        temp_file.flush()
        monkeypatch.setenv("AWS_CONFIG_FILE", str(temp_file.name))
        yield


@pytest.fixture
def missing_bedrock_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    class NoCredentialsSession:
        region_name = "us-east-1"

        def get_credentials(self) -> None:
            return None

    def no_credentials_session(**_kwargs: object) -> NoCredentialsSession:
        return NoCredentialsSession()

    monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
    monkeypatch.setattr("anthropic._cloud_clients.aws._auth._get_session", no_credentials_session)


@pytest.mark.respx()
@pytest.mark.parametrize("beta", [False, True])
@pytest.mark.usefixtures("missing_bedrock_credentials")
def test_missing_credentials(respx_mock: MockRouter, beta: bool) -> None:
    with AnthropicBedrock(aws_region="us-east-1") as client:
        messages = client.beta.messages if beta else client.messages
        with pytest.raises(CredentialsError) as exc_info:
            messages.create(
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                max_tokens=16,
                messages=[{"role": "user", "content": "Hello"}],
            )

    assert str(exc_info.value) == "Could not resolve AWS credentials from session"
    assert not respx_mock.calls


@pytest.mark.respx()
@pytest.mark.parametrize("beta", [False, True])
@pytest.mark.usefixtures("missing_bedrock_credentials")
async def test_missing_credentials_async(respx_mock: MockRouter, beta: bool) -> None:
    async with AsyncAnthropicBedrock(aws_region="us-east-1") as client:
        messages = client.beta.messages if beta else client.messages
        with pytest.raises(CredentialsError) as exc_info:
            await messages.create(
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                max_tokens=16,
                messages=[{"role": "user", "content": "Hello"}],
            )

    assert str(exc_info.value) == "Could not resolve AWS credentials from session"
    assert not respx_mock.calls


@pytest.mark.respx()
def test_messages_retries(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        side_effect=[
            httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
            httpx2.Response(200, json={"foo": "bar"}),
        ]
    )

    sync_client.messages.create(
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": "Say hello there!",
            }
        ],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)

    assert len(calls) == 2

    assert (
        calls[0].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/anthropic.claude-3-5-sonnet-20241022-v2:0/invoke"
    )
    assert (
        calls[1].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/anthropic.claude-3-5-sonnet-20241022-v2:0/invoke"
    )


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_messages_retries_async(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        side_effect=[
            httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
            httpx2.Response(200, json={"foo": "bar"}),
        ]
    )

    await async_client.messages.create(
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": "Say hello there!",
            }
        ],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)

    assert len(calls) == 2

    assert (
        calls[0].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/anthropic.claude-3-5-sonnet-20241022-v2:0/invoke"
    )
    assert (
        calls[1].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/anthropic.claude-3-5-sonnet-20241022-v2:0/invoke"
    )


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(("status", "error", "error_class", "parent_class"), STATUS_ERRORS)
async def test_status_error_class(
    status: int,
    error: dict[str, object],
    error_class: type[APIStatusError],
    parent_class: type[APIStatusError],
    sync: bool,
    respx_mock: MockRouter,
) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(status, json={"type": "error", "error": error}))

    with pytest.raises(parent_class) as exc_info:
        if sync:
            sync_client.with_options(max_retries=0).messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            )
        else:
            await async_client.with_options(max_retries=0).messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Say hello there!"}],
                model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            )

    assert type(exc_info.value) is error_class


@pytest.mark.respx()
def test_application_inference_profile(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        side_effect=[
            httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
            httpx2.Response(200, json={"foo": "bar"}),
        ]
    )

    sync_client.messages.create(
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": "Say hello there!",
            }
        ],
        model="arn:aws:bedrock:us-east-1:123456789012:application-inference-profile/jf2sje1c0jnb",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 2

    assert (
        calls[0].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/arn:aws:bedrock:us-east-1:123456789012:application-inference-profile%2Fjf2sje1c0jnb/invoke"
    )
    assert (
        calls[1].request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/arn:aws:bedrock:us-east-1:123456789012:application-inference-profile%2Fjf2sje1c0jnb/invoke"
    )


@pytest.mark.respx(assert_all_called=False)
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("stream", [False, True], ids=["invoke", "stream"])
@pytest.mark.parametrize("model", DOT_SEGMENT_MODELS)
async def test_dot_segment_model_is_rejected(
    model: str, stream: bool, beta: bool, sync: bool, respx_mock: MockRouter
) -> None:
    route = respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    with pytest.raises(ValueError, match="dot-segment"):
        if sync:
            messages = sync_client.beta.messages if beta else sync_client.messages
            messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )
        else:
            async_messages = async_client.beta.messages if beta else async_client.messages
            await async_messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )

    assert route.call_count == 0


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize(("model", "segment"), SEMICOLON_MODEL_SEGMENTS)
async def test_model_with_semicolon_that_is_not_a_dot_segment_is_sent_raw(
    model: str, segment: bytes, beta: bool, sync: bool, respx_mock: MockRouter
) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    if sync:
        messages = sync_client.beta.messages if beta else sync_client.messages
        messages.create(max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model)
    else:
        async_messages = async_client.beta.messages if beta else async_client.messages
        await async_messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.url.raw_path == b"/model/" + segment + b"/invoke"


@pytest.mark.respx(assert_all_called=False)
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("stream", [False, True], ids=["invoke", "stream"])
@pytest.mark.parametrize("model", EMPTY_MODELS)
async def test_empty_model_is_rejected(
    model: str, stream: bool, beta: bool, sync: bool, respx_mock: MockRouter
) -> None:
    route = respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    with pytest.raises(ValueError, match=re.escape(f"Expected a non-empty value for `model` but received {model!r}")):
        if sync:
            messages = sync_client.beta.messages if beta else sync_client.messages
            messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )
        else:
            async_messages = async_client.beta.messages if beta else async_client.messages
            await async_messages.create(
                max_tokens=1024, messages=[{"role": "user", "content": "Say hello there!"}], model=model, stream=stream
            )

    assert route.call_count == 0


@pytest.mark.respx(assert_all_called=False)
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("path", ["/v1/messages", "/v1/messages/count_tokens"])
async def test_missing_model_is_rejected(path: str, sync: bool, respx_mock: MockRouter) -> None:
    route = respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )
    body = {"max_tokens": 1024, "messages": [{"role": "user", "content": "Say hello there!"}]}

    with pytest.raises(ValueError, match="Expected a non-empty value for `model` but received None"):
        if sync:
            sync_client.post(path, body=body, cast_to=httpx2.Response)
        else:
            await async_client.post(path, body=body, cast_to=httpx2.Response)

    assert route.call_count == 0


sync_api_key_client = AnthropicBedrock(
    aws_region="us-east-1",
    api_key="test-api-key",
)
async_api_key_client = AsyncAnthropicBedrock(
    aws_region="us-east-1",
    api_key="test-api-key",
)


@pytest.mark.respx()
def test_extra_body_anthropic_version_wins(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"}),
    )

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_version": "2000-01-01"},
    )

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert json.loads(request.content)["anthropic_version"] == "2000-01-01"


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_extra_body_anthropic_version_wins_async(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"}),
    )

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_version": "2000-01-01"},
    )

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert json.loads(request.content)["anthropic_version"] == "2000-01-01"


@pytest.mark.respx()
def test_api_key_auth(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"}),
    )

    sync_api_key_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers["Authorization"] == "Bearer test-api-key"


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_api_key_auth_async(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"}),
    )

    await async_api_key_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers["Authorization"] == "Bearer test-api-key"


def test_api_key_from_env(monkeypatch: t.Any) -> None:
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "env-api-key")
    client = AnthropicBedrock(aws_region="us-east-1")
    assert client.api_key == "env-api-key"


@pytest.mark.parametrize("client_class", [AnthropicBedrock, AsyncAnthropicBedrock], ids=["sync", "async"])
def test_copy_overrides_aws_profile(client_class: "type[AnthropicBedrock] | type[AsyncAnthropicBedrock]") -> None:
    client = client_class(aws_region="us-east-1", aws_profile="first")

    assert client.copy(aws_profile="second").aws_profile == "second"


def test_api_key_mutual_exclusion() -> None:
    with pytest.raises(ValueError, match="Cannot specify both"):
        AnthropicBedrock(
            aws_region="us-east-1",
            api_key="test-api-key",
            aws_access_key="example-access-key",
        )


def test_api_key_mutual_exclusion_async() -> None:
    with pytest.raises(ValueError, match="Cannot specify both"):
        AsyncAnthropicBedrock(
            aws_region="us-east-1",
            api_key="test-api-key",
            aws_secret_key="example-secret-key",
        )


def test_api_key_env_mutual_exclusion(monkeypatch: t.Any) -> None:
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "env-api-key")
    with pytest.raises(ValueError, match="Cannot specify both"):
        AnthropicBedrock(
            aws_region="us-east-1",
            aws_access_key="example-access-key",
        )


def request_json(call: MockRequestCall) -> dict[str, t.Any]:
    return cast("dict[str, t.Any]", json.loads(call.request.content))


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_beta_header_translated_to_body(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_headers={"anthropic-beta": "beta-1,beta-2, beta-3"},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2", "beta-3"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_beta_header_translated_to_body_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_headers={"anthropic-beta": "beta-1,beta-2, beta-3"},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2", "beta-3"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_beta_body_only_unchanged(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["beta-1", "beta-2"]},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_beta_body_only_unchanged_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["beta-1", "beta-2"]},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_beta_header_merged_into_body_and_deduped(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["body-1", "body-2"]},
        extra_headers={"anthropic-beta": "header-1, body-2,header-1"},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    # body values keep their positions; header values are appended, deduped
    assert request_json(calls[0])["anthropic_beta"] == ["body-1", "body-2", "header-1"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_beta_header_merged_into_body_and_deduped_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["body-1", "body-2"]},
        extra_headers={"anthropic-beta": "header-1, body-2,header-1"},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["body-1", "body-2", "header-1"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_betas_param_translated_to_body(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.beta.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        betas=["beta-1", "beta-2"],
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_betas_param_translated_to_body_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.beta.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        betas=["beta-1", "beta-2"],
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_no_betas_leaves_body_unchanged(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "anthropic_beta" not in request_json(calls[0])
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_no_betas_leaves_body_unchanged_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "anthropic_beta" not in request_json(calls[0])
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_whitespace_only_beta_header_leaves_body_unchanged(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_headers={"anthropic-beta": " , "},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "anthropic_beta" not in request_json(calls[0])
    assert calls[0].request.headers.get("anthropic-beta") is None


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_whitespace_only_beta_header_leaves_body_unchanged_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    await async_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_headers={"anthropic-beta": " , "},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "anthropic_beta" not in request_json(calls[0])
    assert calls[0].request.headers.get("anthropic-beta") is None


def make_default_beta_client(default_headers: dict[str, str], *, with_middleware: bool = False) -> AnthropicBedrock:
    return AnthropicBedrock(
        aws_region="us-east-1",
        aws_access_key="example-access-key",
        aws_secret_key="example-secret-key",
        default_headers=default_headers,
        middleware=[lambda request, call_next: call_next(request)] if with_middleware else None,
    )


def make_default_beta_client_async(
    default_headers: dict[str, str], *, with_middleware: bool = False
) -> AsyncAnthropicBedrock:
    async def passthrough(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[t.Any]:
        return await call_next(request)

    return AsyncAnthropicBedrock(
        aws_region="us-east-1",
        aws_access_key="example-access-key",
        aws_secret_key="example-secret-key",
        default_headers=default_headers,
        middleware=[passthrough] if with_middleware else None,
    )


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.respx()
def test_default_headers_beta_translated_to_body(respx_mock: MockRouter, with_middleware: bool) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    client = make_default_beta_client({"anthropic-beta": "beta-x, beta-y,beta-x"}, with_middleware=with_middleware)
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    assert request_json(calls[0])["anthropic_beta"] == ["beta-x", "beta-y"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_default_headers_beta_translated_to_body_async(respx_mock: MockRouter, with_middleware: bool) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    client = make_default_beta_client_async(
        {"anthropic-beta": "beta-x, beta-y,beta-x"}, with_middleware=with_middleware
    )
    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    assert request_json(calls[0])["anthropic_beta"] == ["beta-x", "beta-y"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.respx()
def test_default_headers_beta_merged_into_body(respx_mock: MockRouter, with_middleware: bool) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    client = make_default_beta_client({"anthropic-beta": "header-1, body-2"}, with_middleware=with_middleware)
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["body-1", "body-2"]},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    assert request_json(calls[0])["anthropic_beta"] == ["body-1", "body-2", "header-1"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_default_headers_beta_merged_into_body_async(respx_mock: MockRouter, with_middleware: bool) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    client = make_default_beta_client_async({"anthropic-beta": "header-1, body-2"}, with_middleware=with_middleware)
    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_body={"anthropic_beta": ["body-1", "body-2"]},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    assert request_json(calls[0])["anthropic_beta"] == ["body-1", "body-2", "header-1"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.parametrize("via", ["extra_headers", "betas"])
@pytest.mark.respx()
def test_request_betas_replace_default_headers_beta(respx_mock: MockRouter, via: str, with_middleware: bool) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    # deliberately different casing — the suppression must cover the default key's casing too
    client = make_default_beta_client({"Anthropic-Beta": "beta-x"}, with_middleware=with_middleware)
    if via == "betas":
        client.beta.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            betas=["beta-1", "beta-2"],
        )
    else:
        client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            extra_headers={"anthropic-beta": "beta-1,beta-2"},
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    # a per-request header replaces the client-level one, as on the first-party client
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("with_middleware", [False, True], ids=["no-middleware", "middleware"])
@pytest.mark.parametrize("via", ["extra_headers", "betas"])
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_request_betas_replace_default_headers_beta_async(
    respx_mock: MockRouter, via: str, with_middleware: bool
) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    client = make_default_beta_client_async({"Anthropic-Beta": "beta-x"}, with_middleware=with_middleware)
    if via == "betas":
        await client.beta.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            betas=["beta-1", "beta-2"],
        )
    else:
        await client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            extra_headers={"anthropic-beta": "beta-1,beta-2"},
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get("anthropic-beta") is None
    assert request_json(calls[0])["anthropic_beta"] == ["beta-1", "beta-2"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("value", ["beta-1", {"beta-1": True}], ids=["str", "dict"])
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_non_list_beta_body_value_is_sent_as_is(sync: bool, value: object, respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    if sync:
        sync_client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            extra_body={"anthropic_beta": value},
            extra_headers={"anthropic-beta": "header-1"},
        )
    else:
        await async_client.messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Say hello there!"}],
            model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            extra_body={"anthropic_beta": value},
            extra_headers={"anthropic-beta": "header-1"},
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    # the body is left for the API to reject, and the header with it
    assert request_json(calls[0])["anthropic_beta"] == value
    assert calls[0].request.headers.get("anthropic-beta") == "header-1"


def test_region_infer_from_profile(
    mock_aws_config: None,  # noqa: ARG001
    profiles: t.List[AwsConfigProfile],
) -> None:
    client = AnthropicBedrock()
    assert client.aws_region == profiles[0]["region"]


@pytest.mark.parametrize(
    "profiles, aws_profile",
    [
        pytest.param([{"name": "default", "region": "us-east-2"}], "default", id="default profile"),
        pytest.param(
            [{"name": "default", "region": "us-east-2"}, {"name": "custom", "region": "us-west-1"}],
            "custom",
            id="custom profile",
        ),
    ],
)
def test_region_infer_from_specified_profile(
    mock_aws_config: None,  # noqa: ARG001
    profiles: t.List[AwsConfigProfile],
    aws_profile: str,
    monkeypatch: t.Any,
) -> None:
    monkeypatch.setenv("AWS_PROFILE", aws_profile)
    client = AnthropicBedrock()

    assert client.aws_region == next(profile for profile in profiles if profile["name"] == aws_profile)["region"]


@pytest.mark.parametrize(
    "profiles",
    [[{"name": "default", "region": "us-east-2"}, {"name": "custom", "region": "us-west-1"}]],
)
def test_region_infer_from_aws_profile_argument(
    mock_aws_config: None,  # noqa: ARG001
    monkeypatch: t.Any,
) -> None:
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    client = AnthropicBedrock(aws_profile="custom")

    assert client.aws_region == "us-west-1"


@pytest.mark.parametrize("profiles", [[]])
def test_region_is_required(
    mock_aws_config: None,  # noqa: ARG001
    monkeypatch: t.Any,
) -> None:
    for name in ("AWS_REGION", "AWS_DEFAULT_REGION", "AWS_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    with pytest.raises(ValueError, match="No AWS region was provided"):
        AnthropicBedrock()

    with pytest.raises(ValueError, match="No AWS region was provided"):
        AsyncAnthropicBedrock(api_key="test-api-key")

    # an explicit region always wins and skips inference entirely
    assert AnthropicBedrock(aws_region="eu-west-1").aws_region == "eu-west-1"


def test_chunk_bytes_to_sse_typed_event() -> None:
    raw = (
        b'{"type":"message_start","message":{"id":"msg_123","type":"message","role":"assistant",'
        b'"content":[],"model":"claude-x","stop_reason":null,"stop_sequence":null,'
        b'"usage":{"input_tokens":1,"output_tokens":1}}}'
    )
    sse = _chunk_bytes_to_sse(raw)
    assert sse is not None
    assert sse.event == "message_start"
    assert sse.data == raw.decode()


def test_chunk_bytes_to_sse_legacy_completion() -> None:
    raw = b'{"completion":" Hello","stop_reason":null,"model":"claude-2"}'
    sse = _chunk_bytes_to_sse(raw)
    assert sse is not None
    assert sse.event == "completion"


def test_chunk_bytes_to_sse_legacy_completion_with_metrics() -> None:
    raw = (
        b'{"completion":" Hello","stop_reason":"stop_sequence","model":"claude-2",'
        b'"amazon-bedrock-invocationMetrics":{"inputTokenCount":1,"outputTokenCount":1}}'
    )
    sse = _chunk_bytes_to_sse(raw)
    assert sse is not None
    assert sse.event == "completion"


def test_chunk_bytes_to_sse_drops_chunk_without_type_or_completion() -> None:
    raw = b'{"amazon-bedrock-invocationMetrics":{"inputTokenCount":1,"outputTokenCount":1}}'
    assert _chunk_bytes_to_sse(raw) is None


def _eventstream_chunk_frame(payload: t.Mapping[str, object]) -> bytes:
    """Encode `payload` as one `chunk` event in AWS eventstream binary framing."""
    body = json.dumps({"bytes": base64.b64encode(json.dumps(payload).encode()).decode()}).encode()
    return _eventstream_frame(
        {":message-type": "event", ":event-type": "chunk", ":content-type": "application/json"}, body
    )


def _eventstream_frame(header_values: t.Mapping[str, str], body: bytes) -> bytes:
    headers = b""
    for name, value in header_values.items():
        headers += bytes([len(name)]) + name.encode() + b"\x07" + struct.pack(">H", len(value)) + value.encode()
    prelude = struct.pack(">II", 12 + len(headers) + len(body) + 4, len(headers))
    prelude += struct.pack(">I", binascii.crc32(prelude) & 0xFFFFFFFF)
    message = prelude + headers + body
    return message + struct.pack(">I", binascii.crc32(message) & 0xFFFFFFFF)


_INVOCATION_METRICS = {"inputTokenCount": 5, "outputTokenCount": 3, "invocationLatency": 500, "firstByteLatency": 100}
_TYPELESS_CHUNK_STREAM: t.List[t.Dict[str, object]] = [
    {
        "type": "message_start",
        "message": {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "content": [],
            "model": "claude",
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 5, "output_tokens": 1},
        },
    },
    # no `type` and no `completion`: there is no event name to route this by
    {"amazon-bedrock-invocationMetrics": _INVOCATION_METRICS},
    {"type": "message_stop", "amazon-bedrock-invocationMetrics": _INVOCATION_METRICS},
]
_STREAM_WITH_TYPELESS_CHUNK = b"".join(_eventstream_chunk_frame(payload) for payload in _TYPELESS_CHUNK_STREAM)
_STREAM_URL = re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke-with-response-stream")


@pytest.mark.respx()
def test_stream_skips_typeless_chunk(respx_mock: MockRouter) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200, content=_STREAM_WITH_TYPELESS_CHUNK, headers={"content-type": "application/vnd.amazon.eventstream"}
        )
    )
    stream = sync_client.messages.create(
        max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
    )
    events = list(stream)

    assert [e.type for e in events] == ["message_start", "message_stop"]
    assert events[0].type == "message_start" and events[0].message.id == "msg_1"
    assert events[1].to_dict()["amazon-bedrock-invocationMetrics"] == _INVOCATION_METRICS


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_stream_skips_typeless_chunk_async(respx_mock: MockRouter) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200, content=_STREAM_WITH_TYPELESS_CHUNK, headers={"content-type": "application/vnd.amazon.eventstream"}
        )
    )
    stream = await async_client.messages.create(
        max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
    )
    events = [e async for e in stream]

    assert [e.type for e in events] == ["message_start", "message_stop"]
    assert events[0].type == "message_start" and events[0].message.id == "msg_1"
    assert events[1].to_dict()["amazon-bedrock-invocationMetrics"] == _INVOCATION_METRICS


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_middleware_sees_stream_as_sse(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200,
            content=_eventstream_chunk_frame({"type": "message_stop"}),
            headers={"content-type": "application/vnd.amazon.eventstream"},
        )
    )
    seen: list[tuple[str, bytes]] = []

    def record(request: APIRequest, call_next: CallNext) -> APIResponse[t.Any]:
        response = call_next(request)
        seen.append((response.headers["content-type"], response.read()))
        return response

    async def record_async(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[t.Any]:
        response = await call_next(request)
        seen.append((response.headers["content-type"], await response.read()))
        return response

    if sync:
        stream = sync_client.with_middleware(record).messages.create(
            max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
        )
        received = [event.type for event in stream]
    else:
        async_stream = await async_client.with_middleware(record_async).messages.create(
            max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
        )
        received = [event.type async for event in async_stream]

    assert received == ["message_stop"]
    assert seen == [("text/event-stream", b'event: message_stop\ndata: {"type": "message_stop"}\n\n')]


_THROTTLING_MESSAGE = "Too many requests, please wait before trying again."
_EXCEPTION_FRAME = _eventstream_frame(
    {":message-type": "exception", ":exception-type": "throttlingException", ":content-type": "application/json"},
    json.dumps({"message": _THROTTLING_MESSAGE}).encode(),
)
_ERROR_FRAME = _eventstream_frame(
    {":message-type": "error", ":error-code": "InternalFailure", ":error-message": "Something went wrong."}, b""
)


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(
    "frame, error",
    [
        (_EXCEPTION_FRAME, {"type": "throttlingException", "message": _THROTTLING_MESSAGE}),
        (_ERROR_FRAME, {"type": "InternalFailure", "message": "Something went wrong."}),
    ],
    ids=["exception", "error"],
)
async def test_stream_raises_api_error_for_error_frame(
    frame: bytes, error: t.Dict[str, str], sync: bool, respx_mock: MockRouter
) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200,
            content=_eventstream_chunk_frame(_TYPELESS_CHUNK_STREAM[0]) + frame,
            headers={"content-type": "application/vnd.amazon.eventstream"},
        )
    )
    received: t.List[str] = []

    with pytest.raises(APIStatusError) as exc_info:
        if sync:
            for event in sync_client.messages.create(
                max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
            ):
                received.append(event.type)
        else:
            async for event in await async_client.messages.create(
                max_tokens=8, messages=[{"role": "user", "content": "hi"}], model="anthropic.claude-x", stream=True
            ):
                received.append(event.type)

    assert received == ["message_start"]
    assert exc_info.type is APIStatusError
    assert exc_info.value.body == {"type": "error", "error": error}


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_signs_binary_body(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post("https://bedrock-runtime.us-east-1.amazonaws.com/foo").mock(
        return_value=httpx2.Response(200, json={})
    )
    content = b"\x89PNG\r\n\x1a\n\x00\xff\xfe"

    if sync:
        sync_client.post("/foo", content=content, cast_to=httpx2.Response)
    else:
        await async_client.post("/foo", content=content, cast_to=httpx2.Response)

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.content == content
    assert calls[0].request.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")


_FINE_GRAINED_TOOL_STREAM_EVENTS: list[dict[str, object]] = [
    _TYPELESS_CHUNK_STREAM[0],
    {
        "type": "content_block_start",
        "index": 0,
        "content_block": {"type": "tool_use", "id": "toolu_1", "name": "get_weather", "input": {}},
    },
    {
        "type": "content_block_delta",
        "index": 0,
        "delta": {"type": "input_json_delta", "partial_json": '{"city": "San Fr'},
    },
]
_FINE_GRAINED_TOOL_STREAM = b"".join(_eventstream_chunk_frame(payload) for payload in _FINE_GRAINED_TOOL_STREAM_EVENTS)


_FINE_GRAINED_TOOL_STREAM_CASES = pytest.mark.parametrize(
    ("betas", "expected_snapshot"),
    [(["fine-grained-tool-streaming-2025-05-14"], {"city": "San Fr"}), (not_given, {})],
    ids=["fine-grained", "not-fine-grained"],
)


@_FINE_GRAINED_TOOL_STREAM_CASES
@pytest.mark.respx()
def test_stream_fine_grained_tool_streaming_keeps_trailing_strings(
    respx_mock: MockRouter, betas: t.Any, expected_snapshot: dict[str, object]
) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200, content=_FINE_GRAINED_TOOL_STREAM, headers={"content-type": "application/vnd.amazon.eventstream"}
        )
    )
    with sync_client.beta.messages.stream(
        max_tokens=8,
        messages=[{"role": "user", "content": "hi"}],
        model="anthropic.claude-x",
        betas=betas,
    ) as stream:
        snapshots = [event.snapshot for event in stream if event.type == "input_json"]

    assert snapshots == [expected_snapshot]


@_FINE_GRAINED_TOOL_STREAM_CASES
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_stream_fine_grained_tool_streaming_keeps_trailing_strings_async(
    respx_mock: MockRouter, betas: t.Any, expected_snapshot: dict[str, object]
) -> None:
    respx_mock.post(_STREAM_URL).mock(
        return_value=httpx2.Response(
            200, content=_FINE_GRAINED_TOOL_STREAM, headers={"content-type": "application/vnd.amazon.eventstream"}
        )
    )
    async with async_client.beta.messages.stream(
        max_tokens=8,
        messages=[{"role": "user", "content": "hi"}],
        model="anthropic.claude-x",
        betas=betas,
    ) as stream:
        snapshots = [event.snapshot async for event in stream if event.type == "input_json"]

    assert snapshots == [expected_snapshot]


def test_copy_x_stainless_helper_header_appends() -> None:
    # `x-stainless-helper` accumulates across copies instead of being clobbered
    client = sync_client.with_options(default_headers={"x-stainless-helper": "parent"})
    copied = client.with_options(default_headers={"x-stainless-helper": "child"})
    assert copied.default_headers["x-stainless-helper"] == "parent, child"


def test_async_copy_x_stainless_helper_header_appends() -> None:
    # `x-stainless-helper` accumulates across copies instead of being clobbered
    client = async_client.with_options(default_headers={"x-stainless-helper": "parent"})
    copied = client.with_options(default_headers={"x-stainless-helper": "child"})
    assert copied.default_headers["x-stainless-helper"] == "parent, child"


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_copy_with_new_region_sends_to_that_region(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(path__regex="/invoke$").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    if sync:
        sync_client.copy(aws_region="eu-west-1").messages.create(max_tokens=16, messages=[], model="model")
    else:
        await async_client.copy(aws_region="eu-west-1").messages.create(max_tokens=16, messages=[], model="model")

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url.host == "bedrock-runtime.eu-west-1.amazonaws.com"
    assert "/eu-west-1/bedrock/aws4_request" in request.headers["Authorization"]


@pytest.mark.parametrize("client_class", [AnthropicBedrock, AsyncAnthropicBedrock], ids=["sync", "async"])
def test_copy_with_new_region_keeps_supplied_base_url(
    client_class: type[AnthropicBedrock] | type[AsyncAnthropicBedrock],
) -> None:
    client = client_class(aws_region="us-east-1", api_key="test-api-key", base_url="https://example.com")

    assert client.copy(aws_region="eu-west-1").base_url == "https://example.com"


def _bedrock_message(content: t.List[t.Dict[str, t.Any]], stop_reason: str) -> httpx2.Response:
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


def _tool_runner_responses() -> t.List[httpx2.Response]:
    return [
        _bedrock_message(
            [{"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "Paris"}}],
            "tool_use",
        ),
        _bedrock_message([{"type": "text", "text": "It is sunny in Paris."}], "end_turn"),
    ]


def _assert_tool_runner_calls(calls: t.List[MockRequestCall]) -> None:
    assert len(calls) == 2
    for call in calls:
        assert call.request.url.path == "/model/anthropic.claude-haiku-4-5-20251001-v1:0/invoke"
        assert call.request.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")
        assert "x-amz-date" in call.request.headers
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


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
@pytest.mark.respx()
def test_beta_tool_runner_routes_through_invoke(respx_mock: MockRouter) -> None:
    @beta_tool
    def get_weather(city: str) -> str:
        """Get the weather.

        Args:
            city: city name
        """
        return f"sunny in {city}"

    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*")).mock(
        side_effect=_tool_runner_responses()
    )

    final = sync_client.beta.messages.tool_runner(
        model="anthropic.claude-haiku-4-5-20251001-v1:0",
        max_tokens=256,
        messages=[{"role": "user", "content": "weather in Paris?"}],
        tools=[get_weather],
    ).until_done()

    assert final.stop_reason == "end_turn"
    _assert_tool_runner_calls(cast("list[MockRequestCall]", respx_mock.calls))


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_beta_tool_runner_routes_through_invoke_async(respx_mock: MockRouter) -> None:
    @beta_async_tool
    async def get_weather(city: str) -> str:
        """Get the weather.

        Args:
            city: city name
        """
        return f"sunny in {city}"

    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*")).mock(
        side_effect=_tool_runner_responses()
    )

    final = await async_client.beta.messages.tool_runner(
        model="anthropic.claude-haiku-4-5-20251001-v1:0",
        max_tokens=256,
        messages=[{"role": "user", "content": "weather in Paris?"}],
        tools=[get_weather],
    ).until_done()

    assert final.stop_reason == "end_turn"
    _assert_tool_runner_calls(cast("list[MockRequestCall]", respx_mock.calls))


def test_beta_messages_helpers_are_bound() -> None:
    for client in (sync_client, async_client):
        for name in ("create", "parse", "stream", "tool_runner"):
            assert callable(getattr(client.beta.messages, name))


@pytest.mark.asyncio()
async def test_sigv4_signing_runs_off_event_loop_async(monkeypatch: pytest.MonkeyPatch) -> None:
    signing_threads: t.List[int] = []

    def fake_get_auth_headers(**_: object) -> t.Dict[str, str]:
        signing_threads.append(threading.get_ident())
        return {"Authorization": "AWS4-HMAC-SHA256 stub"}

    monkeypatch.setattr("anthropic._cloud_clients.bedrock._client.get_auth_headers", fake_get_auth_headers)

    request = httpx2.Request("POST", "https://bedrock-runtime.us-east-1.amazonaws.com/model/x/invoke", content=b"{}")
    await async_client._prepare_request(request)

    assert len(signing_threads) == 1
    assert signing_threads[0] != threading.get_ident()
    assert request.headers["Authorization"] == "AWS4-HMAC-SHA256 stub"


@pytest.mark.parametrize("connection_header", [True, False], ids=["connection-header", "no-connection-header"])
@pytest.mark.parametrize("method", ["create", "count_tokens"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_signature(sync: bool, method: str, connection_header: bool) -> None:
    requests: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"foo": "bar"})

    http_client = (httpx2.Client if sync else httpx2.AsyncClient)(transport=httpx2.MockTransport(respond))
    if not connection_header:
        del http_client.headers["connection"]

    with time_machine.travel("2026-01-02T03:04:05Z", tick=False):
        messages = (AnthropicBedrock if sync else AsyncAnthropicBedrock)(
            aws_region="us-east-1",
            aws_access_key="example-access-key",
            aws_secret_key="example-secret-key",
            aws_session_token="example-session-token",
            http_client=cast(t.Any, http_client),
        ).messages
        if method == "create":
            result: object = messages.create(
                max_tokens=16,
                messages=[{"role": "user", "content": "Hello"}],
                model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            )
        else:
            result = messages.count_tokens(
                messages=[{"role": "user", "content": "Hello"}],
                model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            )
        if not sync:
            await cast("t.Awaitable[object]", result)

        [request] = requests
        added = {"authorization", "x-amz-date", "x-amz-security-token"}
        expected = AWSRequest(
            method=request.method,
            url=str(request.url),
            headers={name: value for name, value in request.headers.items() if name not in {*added, "connection"}},
            data=request.content,
        )
        credentials = Credentials("example-access-key", "example-secret-key", "example-session-token")
        SigV4Auth(credentials, "bedrock", "us-east-1").add_auth(expected)

    assert ("connection" in request.headers) == connection_header
    assert {name: request.headers[name] for name in added} == {name: expected.headers[name] for name in added}


def test_prepare_options_lifts_anthropic_beta_header_case_insensitively() -> None:
    # Bedrock takes betas in the request body
    options = _prepare_options(
        FinalRequestOptions(
            method="post",
            url="/v1/messages",
            json_data={"model": "anthropic.claude-sonnet-4-5"},
            headers={"Anthropic-Beta": "context-1m-2025-08-07,other-beta"},
        ),
        {},
    )

    assert cast("dict[str, object]", options.json_data).get("anthropic_beta") == [
        "context-1m-2025-08-07",
        "other-beta",
    ]


@pytest.mark.respx()
def test_text_completions_path_is_not_rewritten(respx_mock: MockRouter) -> None:
    route = respx_mock.post("https://bedrock-runtime.us-east-1.amazonaws.com/v1/complete").mock(
        return_value=httpx2.Response(200, json={})
    )

    sync_client.post("/v1/complete", body={"model": "anthropic.claude-v2"}, cast_to=httpx2.Response)

    assert route.called


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_text_completions_path_is_not_rewritten_async(respx_mock: MockRouter) -> None:
    route = respx_mock.post("https://bedrock-runtime.us-east-1.amazonaws.com/v1/complete").mock(
        return_value=httpx2.Response(200, json={})
    )

    await async_client.post("/v1/complete", body={"model": "anthropic.claude-v2"}, cast_to=httpx2.Response)

    assert route.called


@pytest.mark.respx()
def test_betas_param_and_extra_headers_case_variant(respx_mock: MockRouter) -> None:
    # `extra_headers` overrides the header written by `betas`; the winner lands in the body and
    # the header itself is not sent
    respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/model/.*/invoke")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    sync_api_key_client.beta.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        betas=["from-betas-param"],
        extra_headers={"Anthropic-Beta": "from-extra-headers"},
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers.get_list("anthropic-beta") == []
    assert json.loads(calls[0].request.content)["anthropic_beta"] == ["from-extra-headers"]


def test_user_profiles_not_available() -> None:
    for client in (sync_api_key_client, async_api_key_client):
        assert not hasattr(client, "user_profiles")
        assert not hasattr(client.beta, "user_profiles")


@pytest.mark.respx()
def test_user_profile_id_is_sent_in_the_body(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_api_key_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        user_profile_id="uprof_test",
    )

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert "anthropic-user-profile-id" not in call.request.headers
    assert json.loads(call.request.content)["user_profile_id"] == "uprof_test"


@pytest.mark.respx()
def test_client_workspace_id_is_kept(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
    client = sync_api_key_client.with_options(default_headers={"anthropic-workspace-id": "wrkspc_client"})

    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        workspace_id="wrkspc_request",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 2
    assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_client"
    assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_request"


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_client_workspace_id_is_kept_async(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
    client = async_api_key_client.with_options(default_headers={"anthropic-workspace-id": "wrkspc_client"})

    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )
    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        workspace_id="wrkspc_request",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 2
    assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_client"
    assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_request"


@pytest.mark.respx()
def test_user_profile_id_is_not_sent_when_unset(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_api_key_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "anthropic-user-profile-id" not in calls[0].request.headers
    assert "user_profile_id" not in json.loads(calls[0].request.content)


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_managed_agents_request_goes_to_the_control_plane(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(path="/anthropic/v1/agents").mock(return_value=httpx2.Response(200, json={}))

    role: BetaManagedAgentsAWSRoleExecutionIdentityParams = {
        "type": "aws_role",
        "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
    }
    if sync:
        sync_client.beta.agents.create(model="claude-sonnet-4-5", name="Agent", execution_identity=role)
    else:
        await async_client.beta.agents.create(model="claude-sonnet-4-5", name="Agent", execution_identity=role)

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url == "https://bedrock.us-east-1.amazonaws.com/anthropic/v1/agents"
    assert json.loads(request.content) == {"model": "claude-sonnet-4-5", "name": "Agent", "execution_identity": role}
    assert request.headers["anthropic-version"] == ANTHROPIC_API_VERSION
    assert "/us-east-1/bedrock/aws4_request" in request.headers["Authorization"]


@pytest.mark.respx()
def test_managed_agents_request_is_signed_over_the_anthropic_path(
    respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    signed_urls: t.List[str] = []

    def fake_get_auth_headers(*, url: str, **_: object) -> t.Dict[str, str]:
        signed_urls.append(url)
        return {"Authorization": "AWS4-HMAC-SHA256 stub"}

    monkeypatch.setattr("anthropic._cloud_clients.bedrock._client.get_auth_headers", fake_get_auth_headers)
    respx_mock.get(path="/anthropic/v1/agents").mock(return_value=httpx2.Response(200, json={"data": []}))

    sync_client.beta.agents.list()

    assert signed_urls == ["https://bedrock.us-east-1.amazonaws.com/anthropic/v1/agents"]


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(
    ("env", "argument", "assigned", "copy_argument", "expected"),
    [
        pytest.param(None, None, None, None, "https://bedrock.us-east-1.amazonaws.com/anthropic", id="derived"),
        pytest.param("https://example.com", None, None, None, "https://example.com", id="environment"),
        pytest.param(
            None,
            "https://bedrock-runtime.us-east-1.amazonaws.com",
            None,
            None,
            "https://bedrock-runtime.us-east-1.amazonaws.com",
            id="argument equal to the default",
        ),
        pytest.param(
            None,
            "https://example.com/anthropic",
            None,
            None,
            "https://example.com/anthropic",
            id="argument ending in /anthropic",
        ),
        pytest.param(None, None, "https://example.com", None, "https://example.com", id="assigned"),
        pytest.param(None, None, None, "https://example.com", "https://example.com", id="copy argument"),
    ],
)
async def test_copy_keeps_whether_the_base_url_was_supplied(
    sync: bool,
    env: t.Optional[str],
    argument: t.Optional[str],
    assigned: t.Optional[str],
    copy_argument: t.Optional[str],
    expected: str,
    respx_mock: MockRouter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if env is not None:
        monkeypatch.setenv("ANTHROPIC_BEDROCK_BASE_URL", env)
    respx_mock.get(url=f"{expected}/v1/agents").mock(return_value=httpx2.Response(200, json={"data": []}))

    if sync:
        client = AnthropicBedrock(aws_region="us-east-1", api_key="test-api-key", base_url=argument)
        if assigned is not None:
            client.base_url = assigned
        client.copy(base_url=copy_argument).beta.agents.list()
    else:
        aclient = AsyncAnthropicBedrock(aws_region="us-east-1", api_key="test-api-key", base_url=argument)
        if assigned is not None:
            aclient.base_url = assigned
        await aclient.copy(base_url=copy_argument).beta.agents.list()

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url == f"{expected}/v1/agents"


@pytest.mark.respx()
def test_managed_agents_request_keeps_the_anthropic_version_of_the_client(respx_mock: MockRouter) -> None:
    respx_mock.get(path="/anthropic/v1/agents").mock(return_value=httpx2.Response(200, json={"data": []}))

    sync_client.with_options(default_headers={"anthropic-version": "2000-01-01"}).beta.agents.list()

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.headers.get_list("anthropic-version") == ["2000-01-01"]


def test_managed_agents_are_on_the_raw_and_streaming_response_wrappers() -> None:
    for client in (sync_client, async_client):
        assert callable(client.beta.with_raw_response.agents.list)
        assert callable(client.beta.with_streaming_response.agents.list)


@pytest.mark.respx()
def test_managed_agents_request_sends_a_list_in_the_query_with_brackets(respx_mock: MockRouter) -> None:
    respx_mock.get(path="/anthropic/v1/sessions").mock(return_value=httpx2.Response(200, json={"data": []}))

    sync_client.beta.sessions.list(statuses=["idle", "running"])

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url.params.multi_items() == [("statuses[]", "idle"), ("statuses[]", "running")]


@pytest.mark.respx()
def test_messages_request_repeats_the_name_of_a_list_in_the_query(respx_mock: MockRouter) -> None:
    respx_mock.post(INVOKE_URL).mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    sync_client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello there!"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        extra_query={"extra": ["a", "b"]},
    )

    request = cast("list[MockRequestCall]", respx_mock.calls)[0].request
    assert request.url.params.multi_items() == [("extra", "a"), ("extra", "b")]


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_managed_agents_stream_is_read_as_server_sent_events(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.get(path="/anthropic/v1/sessions/session_123/events/stream").mock(
        return_value=httpx2.Response(
            200, content=b'event: session.status_running\ndata: {"type": "session.status_running"}\n\n'
        )
    )

    if sync:
        events = list(sync_client.beta.sessions.events.stream("session_123"))
    else:
        events = [event async for event in await async_client.beta.sessions.events.stream("session_123")]

    assert [event.type for event in events] == ["session.status_running"]


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_custom_headers_from_the_environment_are_signed(sync: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"foo": "bar"})

    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", "x-environment: environment")
    http_client = (httpx2.Client if sync else httpx2.AsyncClient)(transport=httpx2.MockTransport(respond))
    message = (AnthropicBedrock if sync else AsyncAnthropicBedrock)(
        aws_region="us-east-1",
        aws_access_key="example-access-key",
        aws_secret_key="example-secret-key",
        http_client=cast(t.Any, http_client),
    ).messages.create(
        max_tokens=16,
        messages=[{"role": "user", "content": "Hello"}],
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    )
    if not sync:
        await cast("t.Awaitable[object]", message)

    signed_headers = re.search(r"SignedHeaders=([^,]+)", requests[0].headers["authorization"])
    assert signed_headers is not None
    assert "x-environment" in signed_headers.group(1).split(";")


COUNT_TOKENS_MODEL = "anthropic.claude-haiku-4-5-20251001-v1:0"
COUNT_TOKENS_URL = f"https://bedrock-runtime.us-east-1.amazonaws.com/model/{COUNT_TOKENS_MODEL}/count-tokens"


async def count_tokens(*, sync: bool, beta: bool = False, **params: t.Any) -> t.Any:
    client = sync_api_key_client if sync else async_api_key_client
    messages: t.Any = client.beta.messages if beta else client.messages
    result = messages.count_tokens(
        **{"messages": [{"role": "user", "content": "Hello"}], "model": COUNT_TOKENS_MODEL, **params}
    )
    return result if sync else await result


def invoke_model_body(request: httpx2.Request) -> dict[str, t.Any]:
    """The body that a CountTokens request asks Bedrock to count."""
    body = json.loads(request.content)
    assert body == {"input": {"invokeModel": {"body": body["input"]["invokeModel"]["body"]}}}
    return cast("dict[str, t.Any]", json.loads(base64.b64decode(body["input"]["invokeModel"]["body"], validate=True)))


@pytest.mark.respx()
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_sends_an_invoke_model_body(sync: bool, beta: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))
    messages = [{"role": "user", "content": "Héllo, 世界 👋"}]
    tools = [{"name": "get_weather", "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}}}]

    await count_tokens(sync=sync, beta=beta, messages=messages, system="Be brief.", tools=tools)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert call.request.headers["content-type"] == "application/json"
    body = invoke_model_body(call.request)
    assert ("anthropic_beta" in body) == beta
    body.pop("anthropic_beta", None)
    assert body == {
        "anthropic_version": ANTHROPIC_API_VERSION,
        "max_tokens": 1024,
        "messages": messages,
        "system": "Be brief.",
        "tools": tools,
    }


@pytest.mark.respx()
@pytest.mark.parametrize(
    ("beta", "count_type"),
    [pytest.param(False, MessageTokensCount, id="stable"), pytest.param(True, BetaMessageTokensCount, id="beta")],
)
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_returns_the_count(
    sync: bool,
    beta: bool,
    count_type: "type[MessageTokensCount] | type[BetaMessageTokensCount]",
    respx_mock: MockRouter,
) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    count = await count_tokens(sync=sync, beta=beta)

    assert isinstance(count, count_type)
    assert count.input_tokens == 42


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_api_key_auth(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert call.request.headers["Authorization"] == "Bearer test-api-key"
    assert "x-amz-date" not in call.request.headers


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_sends_the_betas_in_the_body(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync, beta=True, betas=["first-beta", "second-beta"])

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    betas = invoke_model_body(call.request)["anthropic_beta"]
    assert betas[:2] == ["first-beta", "second-beta"]
    assert "anthropic-beta" not in call.request.headers


@pytest.mark.respx()
@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"user_profile_id": "uprof_test"}, id="argument"),
        pytest.param({"extra_headers": {"Anthropic-User-Profile-Id": "uprof_test"}}, id="extra-headers"),
    ],
)
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_leaves_the_user_profile_id_out(
    sync: bool, beta: bool, params: dict[str, t.Any], respx_mock: MockRouter
) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync, beta=beta, **params)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert "anthropic-user-profile-id" not in call.request.headers
    assert "user_profile_id" not in invoke_model_body(call.request)


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_leaves_the_client_user_profile_id_out(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))
    client = (sync_api_key_client if sync else async_api_key_client).with_options(
        default_headers={"anthropic-user-profile-id": "uprof_client"}
    )

    count = client.messages.count_tokens(messages=[{"role": "user", "content": "Hello"}], model=COUNT_TOKENS_MODEL)
    if not sync:
        await cast("t.Awaitable[object]", count)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert "anthropic-user-profile-id" not in call.request.headers
    assert "user_profile_id" not in invoke_model_body(call.request)


@pytest.mark.respx()
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_keeps_a_user_profile_id_from_extra_body(
    sync: bool, beta: bool, respx_mock: MockRouter
) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(
        sync=sync, beta=beta, user_profile_id="uprof_header", extra_body={"user_profile_id": "uprof_body"}
    )

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert "anthropic-user-profile-id" not in call.request.headers
    assert invoke_model_body(call.request)["user_profile_id"] == "uprof_body"


@pytest.mark.respx()
@pytest.mark.parametrize(
    ("params", "max_tokens"),
    [
        pytest.param({"thinking": {"type": "enabled", "budget_tokens": 2048}}, 2049, id="budget-above-default"),
        pytest.param({"thinking": {"type": "enabled", "budget_tokens": 1024}}, 1025, id="budget-at-default"),
        pytest.param({"thinking": {"type": "enabled", "budget_tokens": 1023}}, 1024, id="budget-below-default"),
        pytest.param({"thinking": {"type": "adaptive"}}, 1024, id="adaptive"),
        pytest.param({"thinking": {"type": "disabled"}}, 1024, id="disabled"),
        pytest.param({"extra_body": {"max_tokens": 5}}, 5, id="extra-body"),
        pytest.param(
            {"thinking": {"type": "enabled", "budget_tokens": 2048}, "extra_body": {"max_tokens": 5}},
            5,
            id="extra-body-below-budget",
        ),
    ],
)
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_max_tokens(
    sync: bool, params: dict[str, t.Any], max_tokens: int, respx_mock: MockRouter
) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync, **params)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert invoke_model_body(call.request)["max_tokens"] == max_tokens


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_extra_body_anthropic_version_wins(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync, extra_body={"anthropic_version": "2000-01-01"})

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert invoke_model_body(call.request)["anthropic_version"] == "2000-01-01"


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_retries_send_the_same_body(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(
        side_effect=[
            httpx2.Response(503, json={"message": "Service unavailable"}, headers={"retry-after-ms": "10"}),
            httpx2.Response(200, json={"inputTokens": 42}),
        ]
    )

    count = await count_tokens(sync=sync)

    assert count.input_tokens == 42
    first, second = cast("list[MockRequestCall]", respx_mock.calls)
    assert first.request.content == second.request.content
    assert invoke_model_body(second.request)["messages"] == [{"role": "user", "content": "Hello"}]


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_error_is_raised_as_it_is(sync: bool, respx_mock: MockRouter) -> None:
    error = {"message": "The provided model doesn't support counting tokens."}
    route = respx_mock.post(
        "https://bedrock-runtime.us-east-1.amazonaws.com/model/us.anthropic.claude-haiku-4-5-20251001-v1:0/count-tokens"
    ).mock(return_value=httpx2.Response(400, json=error))

    with pytest.raises(BadRequestError) as exc_info:
        await count_tokens(sync=sync, model="us.anthropic.claude-haiku-4-5-20251001-v1:0")

    assert route.call_count == 1
    assert exc_info.value.body == error


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_application_inference_profile(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(url__regex=r".*/count-tokens").mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(
        sync=sync, model="arn:aws:bedrock:us-east-1:123456789012:application-inference-profile/jf2sje1c0jnb"
    )

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert (
        call.request.url
        == "https://bedrock-runtime.us-east-1.amazonaws.com/model/arn:aws:bedrock:us-east-1:123456789012:application-inference-profile%2Fjf2sje1c0jnb/count-tokens"
    )


@pytest.mark.respx()
@pytest.mark.parametrize(("model", "segment"), SEMICOLON_MODEL_SEGMENTS)
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_model_with_semicolon_that_is_not_a_dot_segment_is_sent_raw(
    sync: bool, beta: bool, model: str, segment: bytes, respx_mock: MockRouter
) -> None:
    respx_mock.post(url__regex=r".*/count-tokens").mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    await count_tokens(sync=sync, beta=beta, model=model)

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert call.request.url.raw_path == b"/model/" + segment + b"/count-tokens"


@pytest.mark.respx(assert_all_called=False)
@pytest.mark.parametrize(
    ("model", "message"),
    [
        *[(model, f"Expected a non-empty value for `model` but received {model!r}") for model in EMPTY_MODELS],
        *[(model, "dot-segment") for model in DOT_SEGMENT_MODELS],
    ],
)
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_rejects_the_models_that_invoke_rejects(
    sync: bool, beta: bool, model: str, message: str, respx_mock: MockRouter
) -> None:
    route = respx_mock.post(re.compile(r"https://bedrock-runtime\.us-east-1\.amazonaws\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"inputTokens": 42})
    )

    with pytest.raises(ValueError, match=re.escape(message)):
        await count_tokens(sync=sync, beta=beta, model=model)

    assert route.call_count == 0


@pytest.mark.respx()
@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_response_wrappers_parse_the_count(sync: bool, beta: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))

    if sync:
        messages = sync_api_key_client.beta.messages if beta else sync_api_key_client.messages
        raw_count = messages.with_raw_response.count_tokens(
            messages=[{"role": "user", "content": "Hello"}], model=COUNT_TOKENS_MODEL
        ).parse()
        with messages.with_streaming_response.count_tokens(
            messages=[{"role": "user", "content": "Hello"}], model=COUNT_TOKENS_MODEL
        ) as response:
            streamed_count = response.parse()
    else:
        async_messages = async_api_key_client.beta.messages if beta else async_api_key_client.messages
        raw_response = await async_messages.with_raw_response.count_tokens(
            messages=[{"role": "user", "content": "Hello"}], model=COUNT_TOKENS_MODEL
        )
        raw_count = await raw_response.parse()
        async with async_messages.with_streaming_response.count_tokens(
            messages=[{"role": "user", "content": "Hello"}], model=COUNT_TOKENS_MODEL
        ) as async_response:
            streamed_count = await async_response.parse()

    assert raw_count.input_tokens == 42
    assert streamed_count.input_tokens == 42


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_keeps_the_rest_of_the_response(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42, "other": "kept"}))

    assert (await count_tokens(sync=sync)).to_dict() == {"input_tokens": 42, "other": "kept"}


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_request_of_the_callers_own_keeps_its_response(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))
    path = f"/model/{COUNT_TOKENS_MODEL}/count-tokens"
    body = {"input": {"invokeModel": {"body": base64.b64encode(b'{"max_tokens":1,"messages":[]}').decode()}}}

    if sync:
        response = sync_api_key_client.post(path, body=body, cast_to=object)
    else:
        response = await async_api_key_client.post(path, body=body, cast_to=object)

    assert response == {"inputTokens": 42}


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_count_tokens_rewrite_leaves_control_plane_requests_alone(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post("https://bedrock.us-east-1.amazonaws.com/anthropic/v1/example").mock(
        return_value=httpx2.Response(200, json={"inputTokens": 42})
    )
    respx_mock.post(COUNT_TOKENS_URL).mock(return_value=httpx2.Response(200, json={"inputTokens": 42}))
    body = {"model": COUNT_TOKENS_MODEL, "messages": [{"role": "user", "content": "Hello"}]}
    options = make_request_options(qualifiers={"bedrock": "true"})

    if sync:
        response = sync_api_key_client.post("/v1/example", body=body, cast_to=object, options=options)
    else:
        response = await async_api_key_client.post("/v1/example", body=body, cast_to=object, options=options)
    count = await count_tokens(sync=sync)

    control_plane_call, count_call = cast("list[MockRequestCall]", respx_mock.calls)
    assert json.loads(control_plane_call.request.content) == body
    assert response == {"inputTokens": 42}
    assert invoke_model_body(count_call.request)["messages"] == body["messages"]
    assert count.input_tokens == 42


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_batches_are_refused(sync: bool) -> None:
    with pytest.raises(AnthropicError, match="/v1/messages/batches"):
        if sync:
            sync_api_key_client.messages.batches.list()
        else:
            await async_api_key_client.messages.batches.list()


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_raw_batches_request_is_sent(sync: bool, respx_mock: MockRouter) -> None:
    route = respx_mock.get("https://bedrock-runtime.us-east-1.amazonaws.com/v1/messages/batches")
    route.mock(return_value=httpx2.Response(200, json={"data": []}))

    if sync:
        response = sync_api_key_client.get("/v1/messages/batches", cast_to=object)
    else:
        response = await async_api_key_client.get("/v1/messages/batches", cast_to=object)

    assert response == {"data": []}

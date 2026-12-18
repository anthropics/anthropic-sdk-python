import re
from typing import Type, Union, Optional, cast
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter

from anthropic import AnthropicAWS, AsyncAnthropicAWS, omit
from anthropic.lib.credentials import StaticToken


class MockRequestCall(Protocol):
    request: httpx2.Request


_AWSClientClass = Union[Type[AnthropicAWS], Type[AsyncAnthropicAWS]]
_aws_client_classes = pytest.mark.parametrize("client_cls", [AnthropicAWS, AsyncAnthropicAWS], ids=["sync", "async"])


def _clear_aws_url_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "AWS_REGION",
        "AWS_DEFAULT_REGION",
        "AWS_PROFILE",
        "ANTHROPIC_AWS_BASE_URL",
        "ANTHROPIC_AWS_WORKSPACE_ID",
        "ANTHROPIC_BASE_URL",
    ):
        monkeypatch.delenv(var, raising=False)


def _set_ambient_first_party_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "ambient-key")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "ambient-token")


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_skip_auth_region_request_url(
    sync: bool, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://first-party.example.com")
    _set_ambient_first_party_credentials(monkeypatch)
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.eu-west-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    if sync:
        AnthropicAWS(skip_auth=True, aws_region="eu-west-1", workspace_id="ws-123").messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude-sonnet-4-20250514",
        )
    else:
        await AsyncAnthropicAWS(skip_auth=True, aws_region="eu-west-1", workspace_id="ws-123").messages.create(
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude-sonnet-4-20250514",
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert str(calls[0].request.url) == "https://aws-external-anthropic.eu-west-1.api.aws/v1/messages"
    assert calls[0].request.headers["anthropic-workspace-id"] == "ws-123"
    assert "X-Api-Key" not in calls[0].request.headers
    assert "Authorization" not in calls[0].request.headers


@_aws_client_classes
def test_ambient_first_party_credentials_do_not_warn(
    client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _set_ambient_first_party_credentials(monkeypatch)
    monkeypatch.setattr("anthropic.lib.credentials._auth._warn_once_seen", set[str]())

    client_cls(skip_auth=True, aws_region="eu-west-1", workspace_id="ws-123")

    assert [r.getMessage() for r in caplog.records if r.name == "anthropic.lib.credentials._auth"] == []


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("via", ["copy", "scoped_helper"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_skip_auth_explicit_auth_token_on_copy_is_sent(
    sync: bool, via: str, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    from anthropic.lib._scoped_client import _copy_client_with_bearer_auth

    _clear_aws_url_env(monkeypatch)
    _set_ambient_first_party_credentials(monkeypatch)
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.eu-west-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    if sync:
        client = AnthropicAWS(skip_auth=True, aws_region="eu-west-1", workspace_id="ws-123")
        scoped = (
            client.copy(auth_token="scoped-token")
            if via == "copy"
            else _copy_client_with_bearer_auth(client, auth_token="scoped-token", helper="environments-worker")
        )
        scoped.messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-sonnet-4-20250514"
        )
    else:
        async_client = AsyncAnthropicAWS(skip_auth=True, aws_region="eu-west-1", workspace_id="ws-123")
        async_scoped = (
            async_client.copy(auth_token="scoped-token")
            if via == "copy"
            else _copy_client_with_bearer_auth(async_client, auth_token="scoped-token", helper="environments-worker")
        )
        await async_scoped.messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-sonnet-4-20250514"
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert calls[0].request.headers["Authorization"] == "Bearer scoped-token"
    assert "X-Api-Key" not in calls[0].request.headers


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.parametrize(
    "request_workspace_id, expected",
    [(None, "ws-client"), ("ws-request", "ws-request")],
)
def test_workspace_id_header(respx_mock: MockRouter, request_workspace_id: Optional[str], expected: str) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-client")
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
        workspace_id=request_workspace_id if request_workspace_id is not None else omit,
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert calls[0].request.headers.get("anthropic-workspace-id") == expected


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize(
    "request_workspace_id, expected",
    [(None, "ws-client"), ("ws-request", "ws-request")],
)
async def test_workspace_id_header_async(
    respx_mock: MockRouter, request_workspace_id: Optional[str], expected: str
) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-client")
    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
        workspace_id=request_workspace_id if request_workspace_id is not None else omit,
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert calls[0].request.headers.get("anthropic-workspace-id") == expected


def respond_to_user_profiles(request: httpx2.Request) -> httpx2.Response:
    if request.method == "DELETE":
        return httpx2.Response(200, json={"id": "uprof_test", "type": "user_profile_deleted"})
    if request.method == "GET" and request.url.path.endswith("/user_profiles"):
        return httpx2.Response(200, json={"data": [], "next_page": None})
    return httpx2.Response(200, json={"id": "uprof_test", "type": "user_profile"})


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_user_profiles_requests(sync: bool, respx_mock: MockRouter) -> None:
    user_profiles_url = "https://aws-external-anthropic.us-east-1.api.aws/v1/user_profiles"
    respx_mock.route(url__startswith=user_profiles_url).mock(side_effect=respond_to_user_profiles)

    if sync:
        client = AnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="us-east-1", workspace_id="ws-123"
        )
        client.user_profiles.create()
        client.user_profiles.retrieve("uprof_test")
        client.user_profiles.update("uprof_test")
        client.user_profiles.list()
        client.user_profiles.delete("uprof_test")
    else:
        async_client = AsyncAnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="us-east-1", workspace_id="ws-123"
        )
        await async_client.user_profiles.create()
        await async_client.user_profiles.retrieve("uprof_test")
        await async_client.user_profiles.update("uprof_test")
        await async_client.user_profiles.list()
        await async_client.user_profiles.delete("uprof_test")

    requests = [call.request for call in cast("list[MockRequestCall]", respx_mock.calls)]
    assert [(request.method, str(request.url)) for request in requests] == [
        ("POST", user_profiles_url),
        ("GET", f"{user_profiles_url}/uprof_test"),
        ("POST", f"{user_profiles_url}/uprof_test"),
        ("GET", user_profiles_url),
        ("DELETE", f"{user_profiles_url}/uprof_test"),
    ]
    for request in requests:
        assert request.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")
        assert request.headers["anthropic-workspace-id"] == "ws-123"


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_user_profile_id_header(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post("https://aws-external-anthropic.us-east-1.api.aws/v1/messages").mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )
    client_headers = {"anthropic-user-profile-id": "uprof_client"}

    if sync:
        client = AnthropicAWS(
            aws_access_key="AKID",
            aws_secret_key="secret",
            aws_region="us-east-1",
            workspace_id="ws-123",
            default_headers=client_headers,
        )
        client.messages.create(
            max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude", user_profile_id="uprof_test"
        )
        client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude")
    else:
        async_client = AsyncAnthropicAWS(
            aws_access_key="AKID",
            aws_secret_key="secret",
            aws_region="us-east-1",
            workspace_id="ws-123",
            default_headers=client_headers,
        )
        await async_client.messages.create(
            max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude", user_profile_id="uprof_test"
        )
        await async_client.messages.create(
            max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude"
        )

    requests = [call.request for call in cast("list[MockRequestCall]", respx_mock.calls)]
    assert [request.headers["anthropic-user-profile-id"] for request in requests] == ["uprof_test", "uprof_client"]
    for request in requests:
        assert request.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")


@_aws_client_classes
def test_copy_with_auth_token_keeps_the_api_key(client_cls: _AWSClientClass) -> None:
    client = client_cls(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    copied = client.copy(auth_token="token")
    assert copied._use_sigv4 is False
    assert copied.auth_headers == {"Authorization": "Bearer test-key"}


def test_copy_rejects_real_credentials_provider() -> None:
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    with pytest.raises(TypeError, match="does not support a `credentials` provider"):
        client.copy(credentials=StaticToken("token"))  # pyright: ignore[reportArgumentType]


def test_copy_rejects_real_credentials_provider_async() -> None:
    client = AsyncAnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    with pytest.raises(TypeError, match="does not support a `credentials` provider"):
        client.copy(credentials=StaticToken("token"))  # pyright: ignore[reportArgumentType]


def test_scoped_bearer_client_helper_on_aws() -> None:
    # Regression: the environment poller / worker / session-tool-runner build a
    # scoped sub-client via `_copy_client_with_bearer_auth`, which calls
    # `client.copy(auth_token=..., ...)`. That must work on the AWS client and
    # yield a client that still signs with SigV4 (the bearer token is unused).
    from anthropic.lib._scoped_client import _copy_client_with_bearer_auth

    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    scoped = _copy_client_with_bearer_auth(client, auth_token="unused-under-sigv4", helper="environments-work-poller")
    assert isinstance(scoped, AnthropicAWS)
    assert scoped._use_sigv4 is True
    assert scoped.workspace_id == "ws-123"


def test_scoped_bearer_client_helper_on_aws_async() -> None:
    from anthropic.lib._scoped_client import _copy_client_with_bearer_auth

    client = AsyncAnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    scoped = _copy_client_with_bearer_auth(client, auth_token="unused-under-sigv4", helper="environments-worker")
    assert isinstance(scoped, AsyncAnthropicAWS)
    assert scoped._use_sigv4 is True
    assert scoped.workspace_id == "ws-123"

import os
import re
import sys
import threading
from typing import Dict, List, Type, Union, Optional, cast
from pathlib import Path
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter
from botocore.exceptions import ProfileNotFound, ConfigParseError

from anthropic import AnthropicAWS, AsyncAnthropicAWS, omit
from anthropic._exceptions import AnthropicError
from anthropic.lib.credentials import StaticToken


class MockRequestCall(Protocol):
    request: httpx2.Request


_AWSClientClass = Union[Type[AnthropicAWS], Type[AsyncAnthropicAWS]]
_aws_client_classes = pytest.mark.parametrize("client_cls", [AnthropicAWS, AsyncAnthropicAWS], ids=["sync", "async"])


# --- Initialization ---


def test_init_api_key_mode() -> None:
    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    assert client.api_key == "test-key"
    assert client._use_sigv4 is False


def test_init_sigv4_explicit_creds() -> None:
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-west-2",
        workspace_id="ws-123",
    )
    assert client._use_sigv4 is True
    assert client.api_key is None
    assert client.aws_access_key == "AKID"
    assert client.aws_secret_key == "secret"


def test_init_sigv4_profile() -> None:
    client = AnthropicAWS(aws_profile="my-profile", aws_region="eu-west-1", workspace_id="ws-123")
    assert client._use_sigv4 is True
    assert client.aws_profile == "my-profile"


def test_init_sigv4_default_credential_chain() -> None:
    client = AnthropicAWS(aws_region="us-east-1", workspace_id="ws-123")
    assert client._use_sigv4 is True
    assert client.api_key is None


def test_init_requires_region_for_sigv4(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AWS_REGION", raising=False)
    with pytest.raises(AnthropicError, match="No AWS region was provided"):
        AnthropicAWS(aws_access_key="AKID", aws_secret_key="secret", workspace_id="ws-123")


def test_init_requires_workspace_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
    with pytest.raises(AnthropicError, match="No workspace ID found"):
        AnthropicAWS(api_key="test-key", aws_region="us-east-1")


def test_init_workspace_id_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "env-workspace")
    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1")
    assert client.workspace_id == "env-workspace"


def test_init_async_api_key_mode() -> None:
    client = AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    assert client.api_key == "test-key"
    assert client._use_sigv4 is False


def test_init_async_sigv4() -> None:
    client = AsyncAnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-west-2",
        workspace_id="ws-123",
    )
    assert client._use_sigv4 is True


def test_init_async_requires_workspace_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
    with pytest.raises(AnthropicError, match="No workspace ID found"):
        AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1")


# --- Partial credential validation ---


def test_partial_creds_access_key_only() -> None:
    with pytest.raises(ValueError, match="aws_access_key.*without.*aws_secret_key"):
        AnthropicAWS(aws_access_key="AKID", aws_region="us-east-1", workspace_id="ws-123")


def test_partial_creds_secret_key_only() -> None:
    with pytest.raises(ValueError, match="aws_secret_key.*without.*aws_access_key"):
        AnthropicAWS(aws_secret_key="secret", aws_region="us-east-1", workspace_id="ws-123")


def test_partial_creds_async_access_key_only() -> None:
    with pytest.raises(ValueError, match="aws_access_key.*without.*aws_secret_key"):
        AsyncAnthropicAWS(aws_access_key="AKID", aws_region="us-east-1", workspace_id="ws-123")


# --- skipAuth ---


def test_skip_auth_no_workspace_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
    client = AnthropicAWS(skip_auth=True, base_url="https://custom.example.com")
    assert client._skip_auth is True
    assert client._use_sigv4 is False
    assert client.workspace_id is None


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


@_aws_client_classes
def test_skip_auth_requires_region_or_base_url(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://first-party.example.com")
    with pytest.raises(AnthropicError, match="No AWS region was provided and no base_url"):
        client_cls(skip_auth=True)


@_aws_client_classes
def test_skip_auth_base_url_from_region_arg(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    client = client_cls(skip_auth=True, aws_region="eu-west-1")
    assert client.aws_region == "eu-west-1"
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.eu-west-1.api.aws"


@_aws_client_classes
def test_skip_auth_base_url_from_region_env(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("AWS_REGION", "ap-southeast-1")
    client = client_cls(skip_auth=True)
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.ap-southeast-1.api.aws"


@_aws_client_classes
def test_skip_auth_base_url_env_overrides_region(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://custom-gateway.example.com")
    client = client_cls(skip_auth=True, aws_region="eu-west-1")
    assert str(client.base_url).rstrip("/") == "https://custom-gateway.example.com"


@_aws_client_classes
def test_skip_auth_explicit_base_url_wins(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://custom-gateway.example.com")
    client = client_cls(skip_auth=True, aws_region="eu-west-1", base_url="https://custom.example.com")
    assert str(client.base_url).rstrip("/") == "https://custom.example.com"


def test_skip_auth_async(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
    client = AsyncAnthropicAWS(skip_auth=True, base_url="https://custom.example.com")
    assert client._skip_auth is True
    assert client._use_sigv4 is False


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_skip_auth_no_auth_headers(respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_ambient_first_party_credentials(monkeypatch)
    respx_mock.post(re.compile(r"https://custom\.example\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AnthropicAWS(skip_auth=True, base_url="https://custom.example.com")
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert "X-Api-Key" not in calls[0].request.headers
    assert "Authorization" not in calls[0].request.headers
    assert "X-Amz-Date" not in calls[0].request.headers
    assert "anthropic-workspace-id" not in calls[0].request.headers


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


# --- Environment Variables ---


def test_env_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
    monkeypatch.delenv("AWS_REGION", raising=False)
    client = AnthropicAWS(base_url="https://example.com", workspace_id="ws-123")
    assert client.api_key == "env-key"
    assert client._use_sigv4 is False


def test_env_region(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-southeast-1")
    client = AnthropicAWS(api_key="test-key", workspace_id="ws-123")
    assert client.aws_region == "ap-southeast-1"


def test_env_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://custom-gateway.example.com")
    client = AnthropicAWS(api_key="test-key", workspace_id="ws-123")
    assert str(client.base_url).rstrip("/") == "https://custom-gateway.example.com"


# --- Auth Precedence ---


def test_api_key_arg_takes_precedence_over_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
    client = AnthropicAWS(api_key="arg-key", aws_region="us-east-1", workspace_id="ws-123")
    assert client.api_key == "arg-key"
    assert client._use_sigv4 is False


def test_explicit_aws_creds_suppress_env_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Explicit SigV4 constructor args should suppress ANTHROPIC_AWS_API_KEY env var."""
    monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    assert client._use_sigv4 is True
    assert client.api_key is None


def test_aws_profile_suppresses_env_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
    client = AnthropicAWS(aws_profile="my-profile", aws_region="us-east-1", workspace_id="ws-123")
    assert client._use_sigv4 is True
    assert client.api_key is None


# --- Region / Base URL ---


def test_region_from_constructor() -> None:
    client = AnthropicAWS(api_key="test-key", aws_region="eu-central-1", workspace_id="ws-123")
    assert client.aws_region == "eu-central-1"
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.eu-central-1.api.aws"


def test_region_constructor_overrides_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    client = AnthropicAWS(api_key="test-key", aws_region="eu-west-1", workspace_id="ws-123")
    assert client.aws_region == "eu-west-1"
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.eu-west-1.api.aws"


@pytest.mark.respx()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(
    "aws_profile, region", [(None, "us-east-2"), ("custom", "us-west-1")], ids=["default profile", "aws_profile"]
)
async def test_region_from_profile_request(
    sync: bool,
    aws_profile: Optional[str],
    region: str,
    aws_config_file: None,  # noqa: ARG001
    respx_mock: MockRouter,
) -> None:
    respx_mock.post(path="/v1/messages").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

    if sync:
        AnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_profile=aws_profile, workspace_id="ws-123"
        ).messages.create(max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-haiku-4-5")
    else:
        await AsyncAnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_profile=aws_profile, workspace_id="ws-123"
        ).messages.create(max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-haiku-4-5")

    [call] = cast("list[MockRequestCall]", respx_mock.calls)
    assert call.request.url.host == f"aws-external-anthropic.{region}.api.aws"
    assert f"/{region}/aws-external-anthropic/aws4_request" in call.request.headers["Authorization"]


@_aws_client_classes
def test_region_precedence(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert client_cls(api_key="test-key", workspace_id="ws-123").aws_region == "us-east-2"

    monkeypatch.setenv("AWS_PROFILE", "custom")
    assert client_cls(api_key="test-key", workspace_id="ws-123").aws_region == "us-west-1"
    assert client_cls(skip_auth=True, aws_profile="default").aws_region == "us-east-2"

    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-1")
    assert client_cls(api_key="test-key", workspace_id="ws-123").aws_region == "eu-west-1"
    assert client_cls(aws_profile="custom", workspace_id="ws-123").aws_region == "eu-west-1"

    client = client_cls(aws_profile="custom", aws_region="ap-northeast-1", workspace_id="ws-123")
    assert client.aws_region == "ap-northeast-1"
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.ap-northeast-1.api.aws"


@_aws_client_classes
def test_region_from_missing_profile(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
) -> None:
    with pytest.raises(AnthropicError, match=r"No AWS region was provided.*The config profile \(missing\)") as exc_info:
        client_cls(aws_profile="missing", workspace_id="ws-123")

    assert isinstance(exc_info.value.__cause__, ProfileNotFound)


@_aws_client_classes
def test_region_from_malformed_config_file(
    client_cls: _AWSClientClass, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "config").write_text("[default\n")
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "config"))

    with pytest.raises(AnthropicError, match="No AWS region was provided.*Unable to parse config file") as exc_info:
        client_cls(workspace_id="ws-123")

    assert isinstance(exc_info.value.__cause__, ConfigParseError)


@_aws_client_classes
def test_empty_region_variable(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AWS_REGION", "")
    assert client_cls(api_key="test-key", workspace_id="ws-123").aws_region == "us-east-2"

    # `botocore` reads this one itself, ahead of the profile.
    monkeypatch.setenv("AWS_DEFAULT_REGION", "")
    with pytest.raises(AnthropicError, match="No AWS region was provided and no base_url"):
        client_cls(api_key="test-key", workspace_id="ws-123")


@_aws_client_classes
def test_profile_is_not_read_when_no_region_is_needed(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AWS_PROFILE", "missing")

    assert client_cls(api_key="test-key", base_url="https://example.com", workspace_id="ws-123").aws_region is None
    assert client_cls(skip_auth=True, base_url="https://example.com").aws_region is None

    monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://example.com")
    assert client_cls(api_key="test-key", workspace_id="ws-123").aws_region is None


@_aws_client_classes
def test_profile_is_not_read_without_boto3(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "boto3", None)

    with pytest.raises(AnthropicError, match="No AWS region was provided and no base_url"):
        client_cls(api_key="test-key", workspace_id="ws-123")


def test_base_url_override() -> None:
    client = AnthropicAWS(
        api_key="test-key",
        aws_region="us-east-1",
        base_url="https://custom.example.com",
        workspace_id="ws-123",
    )
    assert str(client.base_url).rstrip("/") == "https://custom.example.com"


def test_api_key_mode_no_region_with_base_url() -> None:
    """API key mode should work without a region if base_url is provided."""
    client = AnthropicAWS(api_key="test-key", base_url="https://custom.example.com", workspace_id="ws-123")
    assert client.aws_region is None
    assert client._use_sigv4 is False


def test_api_key_mode_no_region_no_base_url_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """API key mode without region or base_url should error."""
    monkeypatch.delenv("AWS_REGION", raising=False)
    monkeypatch.delenv("ANTHROPIC_AWS_BASE_URL", raising=False)
    with pytest.raises(AnthropicError, match="No AWS region was provided and no base_url"):
        AnthropicAWS(api_key="test-key", workspace_id="ws-123")


# --- Resources ---


def test_has_all_resources() -> None:
    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    assert client.messages is not None
    assert client.beta is not None
    assert client.models is not None


def test_async_has_all_resources() -> None:
    client = AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    assert client.messages is not None
    assert client.beta is not None
    assert client.models is not None


# --- Request behavior (API key mode) ---


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_api_key_request(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert str(calls[0].request.url) == "https://aws-external-anthropic.us-east-1.api.aws/v1/messages"
    assert calls[0].request.headers["Authorization"] == "Bearer test-key"
    assert "X-Api-Key" not in calls[0].request.headers


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_api_key_request_async(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    await client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert str(calls[0].request.url) == "https://aws-external-anthropic.us-east-1.api.aws/v1/messages"
    assert calls[0].request.headers["Authorization"] == "Bearer test-key"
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


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
def test_retries(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        side_effect=[
            httpx2.Response(500, json={"error": "server error"}, headers={"retry-after-ms": "10"}),
            httpx2.Response(200, json={"foo": "bar"}),
        ]
    )

    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}],
        model="claude-sonnet-4-20250514",
    )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 2


# --- Request behavior (SigV4 mode) ---


@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_binary_file_upload(sync: bool, respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-east-1\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"id": "file_123", "type": "file"})
    )
    png = b"\x89PNG\r\n\x1a\n\x00\xff\xfe"

    if sync:
        AnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="us-east-1", workspace_id="ws-123"
        ).files.upload(file=("x.png", png, "image/png"))
    else:
        await AsyncAnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="us-east-1", workspace_id="ws-123"
        ).files.upload(file=("x.png", png, "image/png"))

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert str(calls[0].request.url) == "https://aws-external-anthropic.us-east-1.api.aws/v1/files"
    assert png in calls[0].request.content
    assert calls[0].request.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")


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


@pytest.mark.respx()
def test_user_profile_action_urls_are_rejected(respx_mock: MockRouter) -> None:
    client = AnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")

    with pytest.raises(AnthropicError, match="action URLs are not supported in the AWS client"):
        client.user_profiles.action_urls.create("uprof_test", action={"type": "enroll_end_user"})
    with pytest.raises(AnthropicError, match="action URLs are not supported in the AWS client"):
        client.user_profiles.action_urls.with_raw_response.create("uprof_test", action={"type": "enroll_end_user"})
    with pytest.raises(AnthropicError, match="action URLs are not supported in the AWS client"):
        client.beta.user_profiles.action_urls.create("uprof_test", action={"type": "enroll_end_user"})

    assert respx_mock.calls.call_count == 0


@pytest.mark.respx()
@pytest.mark.asyncio()
async def test_async_user_profile_action_urls_are_rejected(respx_mock: MockRouter) -> None:
    client = AsyncAnthropicAWS(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")

    with pytest.raises(AnthropicError, match="action URLs are not supported in the AWS client"):
        await client.user_profiles.action_urls.create("uprof_test", action={"type": "enroll_end_user"})
    with pytest.raises(AnthropicError, match="action URLs are not supported in the AWS client"):
        await client.beta.user_profiles.action_urls.create("uprof_test", action={"type": "enroll_end_user"})

    assert respx_mock.calls.call_count == 0


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.respx()
@pytest.mark.asyncio()
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_sigv4_with_options_ignores_ambient_first_party_credentials(
    sync: bool, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    _set_ambient_first_party_credentials(monkeypatch)
    respx_mock.post(re.compile(r"https://aws-external-anthropic\.us-west-2\.api\.aws/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    if sync:
        client = AnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123"
        )
        assert client.api_key is None
        assert client.auth_token is None
        client.with_options(aws_region="us-west-2").messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-sonnet-4-20250514"
        )
    else:
        async_client = AsyncAnthropicAWS(
            aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123"
        )
        assert async_client.api_key is None
        assert async_client.auth_token is None
        await async_client.with_options(aws_region="us-west-2").messages.create(
            max_tokens=1024, messages=[{"role": "user", "content": "Hello"}], model="claude-sonnet-4-20250514"
        )

    calls = cast("list[MockRequestCall]", respx_mock.calls)
    assert len(calls) == 1
    assert str(calls[0].request.url) == "https://aws-external-anthropic.us-west-2.api.aws/v1/messages"
    authorization = calls[0].request.headers["Authorization"]
    assert authorization.startswith("AWS4-HMAC-SHA256 ")
    assert "/us-west-2/" in authorization
    assert "X-Api-Key" not in calls[0].request.headers


# --- copy / with_options ---


def test_copy_preserves_aws_options() -> None:
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        aws_profile="my-profile",
        aws_session_token="token",
        workspace_id="ws-123",
    )
    copied = client.copy()
    assert copied.aws_access_key == "AKID"
    assert copied.aws_secret_key == "secret"
    assert copied.aws_region == "us-east-1"
    assert copied.aws_profile == "my-profile"
    assert copied.aws_session_token == "token"
    assert copied._use_sigv4 is True


def test_copy_overrides_aws_options() -> None:
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    copied = client.copy(aws_access_key="AKID2", aws_secret_key="secret2", workspace_id="ws-456")
    assert copied.aws_access_key == "AKID2"
    assert copied.aws_secret_key == "secret2"
    assert copied.workspace_id == "ws-456"
    assert copied.aws_region == "us-east-1"
    assert str(copied.base_url).rstrip("/") == "https://aws-external-anthropic.us-east-1.api.aws"


@_aws_client_classes
def test_copy_with_auth_token_keeps_the_api_key(client_cls: _AWSClientClass) -> None:
    client = client_cls(api_key="test-key", aws_region="us-east-1", workspace_id="ws-123")
    copied = client.copy(auth_token="token")
    assert copied._use_sigv4 is False
    assert copied.auth_headers == {"Authorization": "Bearer test-key"}


@_aws_client_classes
def test_copy_region_change_rederives_base_url(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    _set_ambient_first_party_credentials(monkeypatch)
    client = client_cls(aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123")
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.eu-west-1.api.aws"

    copied = client.with_options(aws_region="us-west-2")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://aws-external-anthropic.us-west-2.api.aws"
    assert copied.api_key is None and copied.auth_token is None
    assert client.aws_region == "eu-west-1"
    assert str(client.base_url).rstrip("/") == "https://aws-external-anthropic.eu-west-1.api.aws"

    chained = copied.with_options(aws_region="ap-northeast-1")
    assert str(chained.base_url).rstrip("/") == "https://aws-external-anthropic.ap-northeast-1.api.aws"


@_aws_client_classes
def test_copy_keeps_region_from_profile(
    client_cls: _AWSClientClass,
    aws_config_file: None,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = client_cls(aws_access_key="AKID", aws_secret_key="secret", workspace_id="ws-123")
    monkeypatch.setenv("AWS_CONFIG_FILE", os.devnull)

    copied = client.with_options(max_retries=0)
    assert copied.aws_region == "us-east-2"
    assert str(copied.base_url).rstrip("/") == "https://aws-external-anthropic.us-east-2.api.aws"

    moved = client.with_options(aws_region="ap-northeast-1")
    assert moved.aws_region == "ap-northeast-1"
    assert str(moved.base_url).rstrip("/") == "https://aws-external-anthropic.ap-northeast-1.api.aws"


@_aws_client_classes
def test_copy_region_change_rederives_base_url_api_key_mode(
    client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    client = client_cls(api_key="test-key", aws_region="eu-west-1", workspace_id="ws-123")
    copied = client.with_options(aws_region="us-west-2")
    assert str(copied.base_url).rstrip("/") == "https://aws-external-anthropic.us-west-2.api.aws"


@_aws_client_classes
def test_copy_region_change_rederives_base_url_skip_auth(
    client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    _set_ambient_first_party_credentials(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://first-party.example.com")
    client = client_cls(skip_auth=True, aws_region="eu-west-1")
    copied = client.with_options(aws_region="us-west-2")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://aws-external-anthropic.us-west-2.api.aws"
    assert copied.api_key is None and copied.auth_token is None


@_aws_client_classes
def test_copy_region_change_explicit_base_url_wins(
    client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    client = client_cls(aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123")
    copied = client.with_options(aws_region="us-west-2", base_url="https://custom.example.com")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://custom.example.com"

    chained = copied.with_options(aws_region="ap-northeast-1")
    assert chained.aws_region == "ap-northeast-1"
    assert str(chained.base_url).rstrip("/") == "https://custom.example.com"


@_aws_client_classes
def test_copy_region_change_keeps_custom_base_url(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    client = client_cls(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="eu-west-1",
        base_url="https://custom.example.com",
        workspace_id="ws-123",
    )
    copied = client.with_options(aws_region="us-west-2")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://custom.example.com"
    assert str(client.with_options(workspace_id="ws-456").base_url).rstrip("/") == "https://custom.example.com"


@_aws_client_classes
def test_copy_region_change_keeps_env_base_url(client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_aws_url_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://custom-gateway.example.com")
    client = client_cls(aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123")
    copied = client.with_options(aws_region="us-west-2")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://custom-gateway.example.com"


@_aws_client_classes
def test_copy_region_change_keeps_base_url_assigned_after_construction(
    client_cls: _AWSClientClass, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_aws_url_env(monkeypatch)
    client = client_cls(aws_access_key="AKID", aws_secret_key="secret", aws_region="eu-west-1", workspace_id="ws-123")
    client.base_url = "https://gateway.example.com"
    copied = client.with_options(aws_region="us-west-2")
    assert copied.aws_region == "us-west-2"
    assert str(copied.base_url).rstrip("/") == "https://gateway.example.com"


def test_copy_accepts_credentials_none_noop() -> None:
    # `credentials=None` is accepted as a no-op: the AWS client authenticates with
    # SigV4, not a token provider, so there is nothing to clear. The copy stays SigV4.
    client = AnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    copied = client.copy(credentials=None)
    assert copied._use_sigv4 is True
    assert copied.workspace_id == "ws-123"
    assert copied.aws_region == "us-east-1"


def test_copy_accepts_credentials_none_noop_async() -> None:
    client = AsyncAnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    copied = client.copy(credentials=None)
    assert copied._use_sigv4 is True
    assert copied.workspace_id == "ws-123"
    assert copied.aws_region == "us-east-1"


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


@pytest.mark.asyncio()
async def test_sigv4_signing_runs_off_event_loop_async(monkeypatch: pytest.MonkeyPatch) -> None:
    client = AsyncAnthropicAWS(
        aws_access_key="AKID",
        aws_secret_key="secret",
        aws_region="us-east-1",
        workspace_id="ws-123",
    )
    signing_threads: List[int] = []

    def fake_get_auth_headers(**_: object) -> Dict[str, str]:
        signing_threads.append(threading.get_ident())
        return {"Authorization": "AWS4-HMAC-SHA256 stub"}

    monkeypatch.setattr("anthropic.lib.aws._auth.get_auth_headers", fake_get_auth_headers)

    request = httpx2.Request("POST", "https://aws-external-anthropic.us-east-1.api.aws/v1/messages", content=b"{}")
    await client._prepare_request(request)

    assert len(signing_threads) == 1
    assert signing_threads[0] != threading.get_ident()
    assert request.headers["Authorization"] == "AWS4-HMAC-SHA256 stub"
